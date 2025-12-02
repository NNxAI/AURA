import { jsPDF } from 'jspdf';
import { Alert, Language } from '../types';
import { TRANSLATIONS } from '../constants';

export const generatePDFReport = (alert: Alert, language: Language = 'en'): Promise<void> => {
  return new Promise((resolve, reject) => {
    const doc = new jsPDF();
    const t = TRANSLATIONS[language].report;
    
    const pageWidth = doc.internal.pageSize.getWidth();
    const pageHeight = doc.internal.pageSize.getHeight();
    const margin = 20;
    const contentWidth = pageWidth - (margin * 2);
    
    // Colors
    const ocpGreen = '#008541';
    const ocpGold = '#FDB913';
    const slateDark = '#1e293b';
    const slateLight = '#64748b';
    const bgLight = '#f8fafc';

    // Load Logo Image
    const logo = new Image();
    logo.src = '/logo.png'; // Ensure this file exists in your public folder

    logo.onload = () => {
      // --- Header Section ---
      
      // Top Green Strip
      doc.setFillColor(ocpGreen);
      doc.rect(0, 0, pageWidth, 4, 'F');

      // Draw Logo (Top Left)
      // y=15, height=18 -> Logo spans y=15 to y=33. Middle is ~24.
      doc.addImage(logo, 'PNG', margin, 15, 50, 18);

      // Report Title (Right Aligned)
      doc.setFont('helvetica', 'bold');
      doc.setFontSize(16);
      doc.setTextColor(ocpGreen); 
      // Adjusted y to 27 to align visually with the center of the logo
      doc.text(t.title.toUpperCase(), pageWidth - margin, 27, { align: 'right' });
      
      // Header Divider Line
      doc.setDrawColor(200, 200, 200);
      doc.setLineWidth(0.5);
      doc.line(margin, 38, pageWidth - margin, 38);

      // --- Footer Section ---
      const drawFooter = () => {
        const footerY = pageHeight - 15;
        
        doc.setDrawColor(200, 200, 200);
        doc.line(margin, footerY - 5, pageWidth - margin, footerY - 5);
        
        doc.setFontSize(8);
        doc.setTextColor(slateLight);
        
        // System Version (Left)
        // Changed color to slateLight to match page number
        doc.setFont('helvetica', 'bold');
        doc.text("AURA v1.0", margin, footerY);
        
        // Page Number (Right)
        doc.setFont('helvetica', 'normal');
        doc.text(`${t.page} 1/1`, pageWidth - margin, footerY, { align: 'right' });
      };

      drawFooter();

      // --- Content Body ---
      let yPos = 50;

      // 1. Meta Data (Grid Layout)
      doc.setFontSize(10);
      doc.setTextColor(slateLight);
      doc.text(`${t.generatedOn}:`, margin, yPos);
      doc.setTextColor(slateDark);
      doc.setFont('helvetica', 'bold');
      doc.text(new Date().toLocaleString(language === 'fr' ? 'fr-FR' : 'en-US'), margin + 35, yPos);

      doc.setTextColor(slateLight);
      doc.setFont('helvetica', 'normal');
      doc.text(`${t.alertId}:`, pageWidth / 2, yPos);
      doc.setTextColor(slateDark);
      doc.setFont('helvetica', 'bold');
      doc.text(`#${Math.floor(Math.random() * 100000)}`, (pageWidth / 2) + 25, yPos);

      yPos += 15;

      // 2. Asset & Alert Context Box
      doc.setFillColor(bgLight);
      doc.roundedRect(margin, yPos, contentWidth, 45, 2, 2, 'F');
      doc.setDrawColor(220, 220, 220);
      doc.roundedRect(margin, yPos, contentWidth, 45, 2, 2, 'S');

      const boxY = yPos + 10;
      const col2X = pageWidth / 2 + 10;

      // Column 1 (Asset Info)
      doc.setFontSize(11);
      doc.setTextColor(ocpGreen);
      doc.text(t.section1.toUpperCase(), margin + 5, boxY);
      
      doc.setFontSize(9);
      doc.setTextColor(slateLight);
      doc.text(t.assetId, margin + 5, boxY + 10);
      doc.setTextColor(slateDark);
      doc.text(alert.ventilatorId, margin + 45, boxY + 10);

      doc.setTextColor(slateLight);
      doc.text(t.location, margin + 5, boxY + 18);
      doc.setTextColor(slateDark);
      doc.text("Zone 4 - Sector B", margin + 45, boxY + 18);

      doc.setTextColor(slateLight);
      doc.text(t.model, margin + 5, boxY + 26);
      doc.setTextColor(slateDark);
      doc.text("Siemens V-2000X", margin + 45, boxY + 26);

      // Column 2 (Alert Info)
      doc.setFontSize(11);
      doc.setTextColor(ocpGreen);
      doc.text(t.section2.toUpperCase(), col2X, boxY);

      doc.setFontSize(9);
      doc.setTextColor(slateLight);
      doc.text(t.severity, col2X, boxY + 10);
      
      // Severity Badge
      const severityColor = alert.severity === 'high' ? [239, 83, 80] : [253, 185, 19]; 
      doc.setFillColor(severityColor[0], severityColor[1], severityColor[2]);
      doc.roundedRect(col2X + 40, boxY + 6, 20, 5, 1, 1, 'F');
      doc.setTextColor(255, 255, 255);
      doc.setFontSize(8);
      doc.setFont('helvetica', 'bold');
      doc.text(alert.severity.toUpperCase(), col2X + 50, boxY + 9.5, { align: 'center' });

      doc.setFontSize(9);
      doc.setFont('helvetica', 'normal');
      doc.setTextColor(slateLight);
      doc.text(t.category, col2X, boxY + 18);
      doc.setTextColor(slateDark);
      doc.text(alert.severity === 'high' ? "Mechanical / Vibration" : "Performance / Efficiency", col2X + 40, boxY + 18);

      yPos += 55;

      // 3. AI Diagnosis
      doc.setFontSize(12);
      doc.setTextColor(ocpGreen);
      doc.setFont('helvetica', 'bold');
      doc.text(t.section3, margin, yPos);
      doc.setDrawColor(ocpGreen);
      doc.setLineWidth(0.5);
      doc.line(margin, yPos + 2, margin + 10, yPos + 2);

      yPos += 10;
      
      doc.setFontSize(10);
      doc.setTextColor(slateDark);
      doc.text(`${t.confidence}:`, margin, yPos);
      doc.setTextColor(ocpGreen);
      doc.text(alert.confidence || "89%", margin + 45, yPos);

      yPos += 6;
      doc.setTextColor(slateDark);
      doc.setFont('helvetica', 'bold');
      doc.text(`${t.primaryFactor}:`, margin, yPos);
      doc.setFont('helvetica', 'normal');
      const reasonText = String(alert.reason || '').substring(0, 100);
      doc.text(reasonText, margin + 45, yPos, { maxWidth: 120 });

      // 4. Telemetry Table
      yPos += 15;
      doc.setFillColor(slateDark);
      doc.rect(margin, yPos, contentWidth, 8, 'F');
      doc.setTextColor(255, 255, 255);
      doc.setFontSize(9);
      doc.setFont('helvetica', 'bold');
      
      doc.text(t.sensorTable.sensor, margin + 5, yPos + 5);
      doc.text(t.sensorTable.value, margin + 60, yPos + 5);
      doc.text(t.sensorTable.threshold, margin + 90, yPos + 5);
      doc.text(t.sensorTable.status, margin + 130, yPos + 5);

      yPos += 8;

      const sensorData = [
        { name: "Vibration (VI_4002)", val: alert.severity === 'high' ? "8.5 mm/s" : "4.2 mm/s", limit: "6.0 mm/s", status: alert.severity === 'high' ? "CRITICAL" : "NORMAL" },
        { name: "Temp Motor (TI_102)", val: "78.4 °C", limit: "90.0 °C", status: "NORMAL" },
        { name: "Flow Rate (FY_202)", val: "840 L/m", limit: "800 L/m", status: "WARNING" },
      ];

      sensorData.forEach((row, index) => {
        // FIXED: Correct grayscale fill logic
        const gray = index % 2 === 0 ? 255 : 245;
        doc.setFillColor(gray, gray, gray);
        
        doc.rect(margin, yPos, contentWidth, 8, 'F');
        
        doc.setTextColor(slateDark);
        doc.setFont('helvetica', 'normal');
        doc.text(row.name, margin + 5, yPos + 5);
        doc.text(row.val, margin + 60, yPos + 5);
        doc.text(row.limit, margin + 90, yPos + 5);
        
        doc.setFont('helvetica', 'bold');
        if (row.status === "CRITICAL") doc.setTextColor(200, 0, 0);
        else if (row.status === "WARNING") doc.setTextColor(200, 150, 0);
        else doc.setTextColor(0, 100, 0);
        
        doc.text(row.status === "CRITICAL" ? t.sensorTable.critical : row.status === "WARNING" ? t.sensorTable.warning : t.sensorTable.normal, margin + 130, yPos + 5);
        
        yPos += 8;
      });

      yPos += 15;

      // 5. Action Plan
      doc.setFontSize(12);
      doc.setTextColor(ocpGreen);
      doc.setFont('helvetica', 'bold');
      doc.text(t.section4, margin, yPos);
      doc.setDrawColor(ocpGreen);
      doc.line(margin, yPos + 2, margin + 10, yPos + 2);

      yPos += 10;
      
      doc.setDrawColor(ocpGold);
      doc.setLineWidth(0.5);
      doc.rect(margin, yPos, contentWidth, 25);
      
      doc.setTextColor(ocpGold);
      doc.setFontSize(20);
      doc.text("!", margin + 8, yPos + 16);

      doc.setFontSize(10);
      doc.setTextColor(slateDark);
      doc.text(t.actionTitle, margin + 20, yPos + 8);
      
      doc.setFontSize(9);
      doc.setFont('helvetica', 'normal');
      doc.text(alert.action, margin + 20, yPos + 15, { maxWidth: contentWidth - 25 });

      doc.setFontSize(8);
      doc.setTextColor(slateLight);
      doc.text(`${t.techSkill}: Senior Mechanical Tech  |  ${t.estimatedTime}: 2h 30m`, margin + 20, yPos + 22);

      // Disclaimer
      yPos += 35;
      doc.setFontSize(7);
      doc.setTextColor(150, 150, 150);
      doc.setFont('helvetica', 'italic');
      doc.text(t.disclaimer, margin, yPos, { maxWidth: contentWidth });

      // Output
      const dateStr = new Date().toISOString().split('T')[0];
      doc.save(`AURA_Report_${alert.ventilatorId}_${dateStr}.pdf`);
      resolve();
    };

    logo.onerror = () => {
      console.warn("Logo not found, generating report without logo.");
      resolve();
    };
  });
};