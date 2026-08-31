// QA_BugReport.gs — Google Apps Script for colour-coded QA bug tracker
// Paste this into Extensions → Apps Script, then run setupQAReport

function setupQAReport() {
  const ss = SpreadsheetApp.getActiveSpreadsheet();

  // Create or clear sheets
  const sheetNames = ["Dashboard", "QA Bug Report", "Bug Data (Paste Here)"];
  sheetNames.forEach(name => {
    let sheet = ss.getSheetByName(name);
    if (!sheet) sheet = ss.insertSheet(name);
    else sheet.clearContents().clearFormats();
  });

  setupDataSheet(ss.getSheetByName("Bug Data (Paste Here)"));
  setupBugReportSheet(ss.getSheetByName("QA Bug Report"));
  setupDashboard(ss.getSheetByName("Dashboard"));

  addMenu();
  ss.setActiveSheet(ss.getSheetByName("Bug Data (Paste Here)"));
  SpreadsheetApp.getUi().alert("✅ QA Report setup complete!\n\nPaste your bug rows into the 'Bug Data (Paste Here)' tab, then click:\n🐛 QA Tools → Generate / Refresh Report");
}

function setupDataSheet(sheet) {
  sheet.setFrozenRows(1);
  const headers = ["Bug ID", "Page URL", "Component Name", "Issue Type", "Description", "Expected (Figma)", "Actual (Website)", "Severity", "Status", "Notes"];
  sheet.getRange(1, 1, 1, headers.length).setValues([headers])
    .setBackground("#D0E8FF").setFontWeight("bold").setHorizontalAlignment("center");

  const widths = [90, 200, 160, 120, 300, 220, 220, 100, 100, 200];
  widths.forEach((w, i) => sheet.setColumnWidth(i + 1, w));

  // Dropdowns for Severity and Status
  const sevRule = SpreadsheetApp.newDataValidation().requireValueInList(["Critical","Major","Minor"]).build();
  const statusRule = SpreadsheetApp.newDataValidation().requireValueInList(["Open","In Progress","Fixed","Closed","Won't Fix"]).build();
  sheet.getRange("H2:H1000").setDataValidation(sevRule);
  sheet.getRange("I2:I1000").setDataValidation(statusRule);
}

function setupBugReportSheet(sheet) {
  sheet.setFrozenRows(3);
  // Title
  sheet.getRange("A1:J1").merge().setValue("🐛 UI QA Bug Report")
    .setBackground("#D0E8FF").setFontSize(16).setFontWeight("bold").setHorizontalAlignment("center");
  sheet.setRowHeight(1, 40);

  const headers = ["Bug ID","Page URL","Component","Issue Type","Description","Expected (Figma)","Actual (Website)","Severity","Status","Notes"];
  sheet.getRange(3, 1, 1, headers.length).setValues([headers])
    .setBackground("#4A90D9").setFontColor("#FFFFFF").setFontWeight("bold").setHorizontalAlignment("center");

  const widths = [80, 180, 160, 120, 300, 220, 220, 90, 110, 200];
  widths.forEach((w, i) => sheet.setColumnWidth(i + 1, w));
}

function setupDashboard(sheet) {
  sheet.getRange("A1:F1").merge().setValue("📊 QA Dashboard")
    .setBackground("#D0E8FF").setFontSize(18).setFontWeight("bold").setHorizontalAlignment("center");
  sheet.setRowHeight(1, 50);

  // Summary stats section
  const labels = [["Total Bugs","Critical","Major","Minor","Components Tested","Components Passing"]];
  sheet.getRange(3, 1, 1, 6).setValues(labels)
    .setBackground("#4A90D9").setFontColor("#FFFFFF").setFontWeight("bold").setHorizontalAlignment("center");
  sheet.getRange(4, 1, 1, 6).setValues([["=COUNTA('Bug Data (Paste Here)'!A2:A1000)",
    "=COUNTIF('Bug Data (Paste Here)'!H2:H1000,\"Critical\")",
    "=COUNTIF('Bug Data (Paste Here)'!H2:H1000,\"Major\")",
    "=COUNTIF('Bug Data (Paste Here)'!H2:H1000,\"Minor\")",
    "=COUNTA(UNIQUE(FILTER('Bug Data (Paste Here)'!C2:C1000,'Bug Data (Paste Here)'!C2:C1000<>\"\")))",
    ""
  ]]).setFontSize(14).setFontWeight("bold").setHorizontalAlignment("center");

  const fills = ["#F2F2F2","#FFD7D7","#FFE4C4","#FFFACD","#F2F2F2","#D7F5D7"];
  fills.forEach((c, i) => sheet.getRange(4, i+1).setBackground(c));

  // Component breakdown header
  sheet.getRange("A7:F7").setValues([["Component","Total","Critical","Major","Minor","Status"]])
    .setBackground("#4A90D9").setFontColor("#FFFFFF").setFontWeight("bold").setHorizontalAlignment("center");
  sheet.setRowHeight(7, 30);

  const widths2 = [200, 80, 90, 80, 80, 140];
  widths2.forEach((w, i) => sheet.setColumnWidth(i + 1, w));
}

function generateReport() {
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  const dataSheet = ss.getSheetByName("Bug Data (Paste Here)");
  const reportSheet = ss.getSheetByName("QA Bug Report");
  const dashSheet = ss.getSheetByName("Dashboard");

  const data = dataSheet.getDataRange().getValues();
  if (data.length < 2) {
    SpreadsheetApp.getUi().alert("No bug data found. Paste rows into the 'Bug Data (Paste Here)' tab first.");
    return;
  }

  // Clear existing report rows (keep header rows 1-3)
  const lastRow = reportSheet.getLastRow();
  if (lastRow > 3) reportSheet.getRange(4, 1, lastRow - 3, 10).clearContent().clearFormat();

  const rows = data.slice(1).filter(r => r[0] !== "");
  const sevOrder = {"Critical": 0, "Major": 1, "Minor": 2};

  // Sort by component then severity
  rows.sort((a, b) => {
    const compDiff = String(a[2]).localeCompare(String(b[2]));
    if (compDiff !== 0) return compDiff;
    return (sevOrder[a[7]] || 2) - (sevOrder[b[7]] || 2);
  });

  // Write rows
  rows.forEach((row, idx) => {
    const rNum = idx + 4;
    reportSheet.getRange(rNum, 1, 1, 10).setValues([row]);
    reportSheet.setRowHeight(rNum, 28);

    const sev = row[7];
    let fillColor = "#FFFFFF";
    if (sev === "Critical") fillColor = "#FFD7D7";
    else if (sev === "Major") fillColor = "#FFE4C4";
    else if (sev === "Minor") fillColor = "#FFFACD";

    reportSheet.getRange(rNum, 1, 1, 10).setBackground(fillColor);

    // Status colour
    const status = row[8];
    let statusColor = "#FFFFFF";
    if (status === "Fixed") statusColor = "#D7F5D7";
    else if (status === "In Progress") statusColor = "#D0E8FF";
    else if (status === "Won't Fix") statusColor = "#E0E0E0";
    reportSheet.getRange(rNum, 9).setBackground(statusColor);
  });

  // Rebuild dashboard component table
  buildDashboardComponents(dashSheet, rows);

  SpreadsheetApp.getUi().alert(`✅ Report refreshed! ${rows.length} bugs loaded.`);
}

function buildDashboardComponents(dashSheet, rows) {
  // Clear old component rows
  const last = dashSheet.getLastRow();
  if (last > 7) dashSheet.getRange(8, 1, last - 7, 6).clearContent().clearFormat();

  // Aggregate
  const comps = {};
  rows.forEach(row => {
    const comp = String(row[2]).split("—")[0].trim();
    const sev = row[7];
    if (!comps[comp]) comps[comp] = {Critical: 0, Major: 0, Minor: 0};
    if (sev in comps[comp]) comps[comp][sev]++;
  });

  let r = 8;
  Object.entries(comps).sort((a,b) => a[0].localeCompare(b[0])).forEach(([comp, stats]) => {
    const total = stats.Critical + stats.Major + stats.Minor;
    let status = "✅ Pass";
    let statusFill = "#D7F5D7";
    if (stats.Critical > 0) { status = "🔴 Critical"; statusFill = "#FFD7D7"; }
    else if (stats.Major > 0) { status = "⚠️ Major"; statusFill = "#FFE4C4"; }
    else if (stats.Minor > 0) { status = "🟡 Minor"; statusFill = "#FFFACD"; }

    dashSheet.getRange(r, 1, 1, 6).setValues([[comp, total, stats.Critical, stats.Major, stats.Minor, status]]);

    if (stats.Critical > 0) dashSheet.getRange(r, 3).setBackground("#FFD7D7");
    if (stats.Major > 0) dashSheet.getRange(r, 4).setBackground("#FFE4C4");
    if (stats.Minor > 0) dashSheet.getRange(r, 5).setBackground("#FFFACD");
    dashSheet.getRange(r, 6).setBackground(statusFill);
    dashSheet.getRange(r, 1, 1, 6).setHorizontalAlignment("center");
    r++;
  });
}

function addMenu() {
  SpreadsheetApp.getUi().createMenu("🐛 QA Tools")
    .addItem("Generate / Refresh Report", "generateReport")
    .addItem("Setup / Reset Sheets", "setupQAReport")
    .addToUi();
}

function onOpen() {
  addMenu();
}
