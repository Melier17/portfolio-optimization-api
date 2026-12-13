import { NextRequest, NextResponse } from "next/server";
import * as XLSX from "xlsx";
import Papa from "papaparse";

export const runtime = "nodejs";

const MAX_BYTES = 5 * 1024 * 1024;
const MAX_PDF_PAGES = 50;
const DATE_HEADER = /^(date|datetime|timestamp)$/i;

function csvEscape(value: unknown): string {
  const text = value == null ? "" : String(value);
  return /[",\n\r]/.test(text) ? '"' + text.replace(/"/g, '""') + '"' : text;
}

async function extractPdfText(bytes: Buffer): Promise<string> {
  const { getDocument } = await import("pdfjs-dist/legacy/build/pdf.mjs");
  const loadingTask = getDocument({
    data: new Uint8Array(bytes),
    useSystemFonts: true,
    isEvalSupported: false,
  });
  const document = await loadingTask.promise;

  if (document.numPages > MAX_PDF_PAGES) {
    await document.destroy();
    throw new Error("El PDF supera el límite de 50 páginas para la importación.");
  }

  const pages: string[] = [];
  try {
    for (let pageNumber = 1; pageNumber <= document.numPages; pageNumber += 1) {
      const page = await document.getPage(pageNumber);
      const content = await page.getTextContent();
      const lines: Array<{ y: number; parts: Array<{ x: number; text: string }> }> = [];

      for (const item of content.items) {
        if (!("str" in item) || !item.str.trim()) continue;
        const x = item.transform[4];
        const y = item.transform[5];
        let line = lines.find((candidate) => Math.abs(candidate.y - y) <= 2.5);
        if (!line) {
          line = { y, parts: [] };
          lines.push(line);
        }
        line.parts.push({ x, text: item.str.trim() });
      }

      lines.sort((a, b) => b.y - a.y);
      pages.push(
        lines
          .map((line) =>
            line.parts
              .sort((a, b) => a.x - b.x)
              .map((part) => part.text)
              .join("  ")
          )
          .join("\n")
      );
      page.cleanup();
    }
  } finally {
    await document.destroy();
  }

  return pages.join("\n");
}

function parsePdfTable(text: string): string {
  const lines = text
    .split(/\r?\n/)
    .map((line) => line.trim())
    .filter(Boolean);

  for (let start = 0; start < lines.length; start += 1) {
    const header = lines[start].split(/\s{2,}|\t+/).map((cell) => cell.trim()).filter(Boolean);
    if (header.length < 3 || !DATE_HEADER.test(header[0])) continue;

    const rows: string[][] = [[header[0], ...header.slice(1)]];
    for (const line of lines.slice(start + 1)) {
      const cells = line.split(/\s{2,}|\t+/).map((cell) => cell.trim()).filter(Boolean);
      if (cells.length !== header.length) continue;
      if (!/^\d{4}[-/]\d{1,2}[-/]\d{1,2}$/.test(cells[0])) continue;
      if (!cells.slice(1).every((cell) => Number.isFinite(Number(cell.replace(/%$/, ""))))) continue;
      rows.push(
        cells.map((cell, index) =>
          index > 0 && cell.endsWith("%") ? String(Number(cell.slice(0, -1)) / 100) : cell
        )
      );
    }
    if (rows.length > 1) return rows.map((row) => row.map(csvEscape).join(",")).join("\n");
  }

  throw new Error(
    "No se encontró una tabla digital compatible. El PDF debe contener una tabla seleccionable con fecha y al menos dos columnas numéricas; los PDF escaneados requieren OCR."
  );
}

export async function POST(request: NextRequest) {
  try {
    const form = await request.formData();
    const file = form.get("file");
    if (!(file instanceof File)) {
      return NextResponse.json({ detail: "Selecciona un archivo para analizar." }, { status: 400 });
    }
    if (file.size === 0 || file.size > MAX_BYTES) {
      return NextResponse.json(
        { detail: file.size === 0 ? "El archivo está vacío." : "El archivo supera el límite de 5 MB." },
        { status: 413 }
      );
    }

    const name = file.name.toLowerCase();
    const bytes = Buffer.from(await file.arrayBuffer());
    let csv: string;

    if (name.endsWith(".csv")) {
      csv = bytes.toString("utf-8");
    } else if (name.endsWith(".xlsx")) {
      const workbook = XLSX.read(bytes, { type: "buffer", cellDates: true });
      const firstSheet = workbook.Sheets[workbook.SheetNames[0]];
      if (!firstSheet) throw new Error("El libro de Excel no contiene hojas.");
      csv = XLSX.utils.sheet_to_csv(firstSheet, { blankrows: false });
    } else if (name.endsWith(".pdf")) {
      const extractedText = await extractPdfText(bytes);
      csv = parsePdfTable(extractedText);
    } else {
      return NextResponse.json({ detail: "Formato no admitido. Usa CSV, XLSX o PDF." }, { status: 415 });
    }

    const parsedCsv = Papa.parse<string[]>(csv, { skipEmptyLines: true });
    if (parsedCsv.errors.length) throw new Error("No se pudo interpretar la tabla del archivo.");
    const rows = parsedCsv.data;
    const columns = (rows[0] || []).map((column) => column.trim());
    const preview = rows.slice(1, 6);
    if (columns.length < 3 || rows.length < 3 || !DATE_HEADER.test(columns[0])) {
      throw new Error("Se requiere una primera columna de fecha, al menos dos activos y dos observaciones.");
    }
    if (columns.some((column) => !column) || new Set(columns).size !== columns.length) {
      throw new Error("Los nombres de las columnas deben ser únicos y no pueden estar vacíos.");
    }
    if (rows.slice(1).some((row) => row.length !== columns.length)) {
      throw new Error("La tabla contiene filas con un número distinto de columnas.");
    }
    const dates = rows.slice(1).map((row) => row[0]?.trim() || "");
    if (dates.some((date) => !date || Number.isNaN(Date.parse(date)))) {
      throw new Error("La primera columna debe contener fechas válidas.");
    }
    if (new Set(dates).size !== dates.length) {
      throw new Error("La columna de fechas contiene observaciones duplicadas.");
    }
    const invalidValue = rows.slice(1).some((row) =>
      row.slice(1).some((cell) => {
        const value = Number(cell);
        return cell.trim() === "" || !Number.isFinite(value) || value <= -1;
      })
    );
    if (invalidValue) {
      throw new Error("Las columnas de activos deben contener rendimientos numéricos decimales mayores que -100%.");
    }

    return NextResponse.json({
      csv,
      fileName: file.name,
      sourceFormat: name.endsWith(".xlsx") ? "XLSX" : name.endsWith(".pdf") ? "PDF" : "CSV",
      columns,
      observations: rows.length - 1,
      preview,
    });
  } catch (error) {
    const detail = error instanceof Error ? error.message : "No fue posible leer el archivo.";
    return NextResponse.json({ detail }, { status: 422 });
  }
}
