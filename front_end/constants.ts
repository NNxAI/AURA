
import { Alert } from './types';

export const APP_NAME = "AURA";

// OCP Colors for Charts
export const CHART_COLORS = {
  temperature_moteur: '#ef5350',      // Red - Température côté moteur
  temperature_oppose: '#ff9800',      // Orange - Température côté opposé
  vibration_moteur: '#FDB913',        // OCP Gold - Vibration côté moteur
  vibration_oppose: '#008541',        // OCP Green - Vibration côté opposé
  amperage: '#3f51b5',                // Indigo - Ampérage du moteur
  ouverture_volets: '#00bcd4',        // Cyan - Ouverture volets
  risk: '#ef5350',                    // Red
  grid: '#eeeeee',
  text: '#7b809a'
};

// Mock Data for Page 2: Digital Twin Timeline
export const TIMELINE_DATA = [
  { time: '00:00', temperature: 45, vibration: 12, airflow: 90, riskScore: 10 },
  { time: '04:00', temperature: 46, vibration: 14, airflow: 88, riskScore: 12 },
  { time: '08:00', temperature: 48, vibration: 15, airflow: 85, riskScore: 15 },
  { time: '12:00', temperature: 52, vibration: 22, airflow: 82, riskScore: 25 },
  { time: '16:00', temperature: 58, vibration: 35, airflow: 78, riskScore: 45 },
  { time: '20:00', temperature: 65, vibration: 48, airflow: 70, riskScore: 60 },
  { time: '24:00', temperature: 72, vibration: 60, airflow: 65, riskScore: 75 },
  { time: '28:00', temperature: 78, vibration: 75, airflow: 50, riskScore: 85 },
  { time: '32:00', temperature: 85, vibration: 88, airflow: 40, riskScore: 95 }, // Breakdown imminent
  { time: '36:00', temperature: 40, vibration: 10, airflow: 92, riskScore: 5, breakdownEvent: true }, // Reset post maintenance
];

// Hardcoded Alerts for Page 3 - FOCUSED ON VENTILATOR C07 ONLY
export const ALERTS_DATA: Alert[] = [
  {
    id: '1',
    severity: 'high',
    title: '🔴 High Risk — Possible Failure in ~30 hours',
    ventilatorId: 'Ventilator C-07',
    reason: 'Pattern matches breakdowns in: Jan 2020, March 2020.',
    action: 'Schedule Unscheduled Maintenance immediately.',
    confidence: '89%'
  },
  {
    id: '2',
    severity: 'medium',
    title: '🔶 Medium Risk — Airflow Restriction',
    ventilatorId: 'Ventilator C-07',
    reason: 'Secondary intake showing 15% reduced efficiency.',
    action: 'Inspect Intake Filter B.',
    confidence: '72%'
  }
];

export const WEEKLY_RISK_DATA = [
  { day: 'M', value: 2 },
  { day: 'T', value: 3 },
  { day: 'W', value: 2 },
  { day: 'T', value: 4 },
  { day: 'F', value: 3 },
  { day: 'S', value: 2 },
  { day: 'S', value: 3 },
];

export const TRANSLATIONS = {
  en: {
    // ... (Keep existing sidebar, common, actions, guide, settings) ...
    sidebar: {
      mainMenu: "Main Menu",
      dashboard: "Dashboard",
      digitalTwin: "Condition Monitoring",
      alerts: "Alert",
      management: "Management",
      technicians: "Human Resources",
      settings: "Settings",
      guide: "User Guide"
    },
    common: {
      appName: "Predictive Maint.",
      online: "Online",
      support: "Contact Support"
    },
    actions: {
      view: "View",
      upload: "Upload",
      generateReport: "Generate Report"
    },
    guide: {
      title: "User Guide",
      subtitle: "Welcome to the AURA Predictive Maintenance system. This guide outlines the core workflows.",
      cards: {
        monitor: { title: "Monitor", desc: "Real-time tracking of critical assets. View live sensor telemetry." },
        diagnostics: { title: "AI Diagnostics", desc: "Automated failure prediction models run continuously." },
        action: { title: "Action", desc: "Assign technicians and schedule maintenance windows." }
      },
      workflow: {
        title: "Workflow Overview",
        step1: { title: "System Alert", desc: "When a sensor threshold is breached, an alert is generated." },
        step2: { title: "Investigation", desc: "Operators review the Digital Twin timeline." },
        step3: { title: "Resolution", desc: "A work order is created and technicians are assigned." }
      },
      excelGuide: {
        title: "Excel Import Format",
        desc: "To bulk import technicians, upload an Excel file (.xlsx) with the following columns (header optional):",
        format: "Name, Role, Phone Number",
        example: "John Doe, MECANIQUE, +212 600 000 000"
      }
    },
    settings: {
      title: "System Settings",
      description: "Configure your preferences and dashboard environment.",
      languageTitle: "Language & Region",
      interfaceLang: "Interface Language",
      langDesc: "Select your preferred language for the dashboard.",
      notifications: "Notifications",
      email: "Critical Alerts (Email)",
      sms: "Daily Summary (SMS)",
      updates: "System Updates"
    },
    // NEW REPORT TRANSLATIONS
    report: {
      title: "Predictive Maintenance Report",
      subtitle: "Automated Anomaly Detection & Risk Assessment",
      generatedOn: "Generated on",
      page: "Page",
      confidential: "CONFIDENTIAL - INTERNAL USE ONLY",
      section1: "Asset Information",
      assetId: "Asset ID",
      location: "Location",
      model: "Equipment Model",
      installDate: "Install Date",
      section2: "Alert Context",
      alertId: "Alert ID",
      severity: "Severity Level",
      detectedAt: "Detection Time",
      category: "Failure Category",
      section3: "AI Diagnostic Analysis",
      confidence: "AI Confidence Score",
      primaryFactor: "Primary Risk Factor",
      diagnosisDetails: "Diagnostic Details",
      sensorTable: {
        header: "Telemetry Snapshot",
        sensor: "Sensor",
        value: "Reading",
        threshold: "Threshold",
        status: "Status",
        normal: "Normal",
        warning: "Warning",
        critical: "Critical"
      },
      section4: "Recommended Actions",
      actionTitle: "Work Order Instructions",
      techSkill: "Required Skillset",
      estimatedTime: "Est. Repair Time",
      disclaimer: "This report is generated by the AURA AI engine based on real-time sensor telemetry. Field verification is required before maintenance execution."
    }
  },
  fr: {
    // ... (Keep existing sidebar, common, actions, guide, settings) ...
    sidebar: {
      mainMenu: "Menu Principal",
      dashboard: "Tableau de bord",
      digitalTwin: "Surveillance Continue",
      alerts: "Alerte",
      management: "Gestion",
      technicians: "Ressources Humaines",
      settings: "Paramètres",
      guide: "Guide Utilisateur"
    },
    common: {
      appName: "Maint. Prédictive",
      online: "En Ligne",
      support: "Contacter Support"
    },
    actions: {
      view: "Voir",
      upload: "Télécharger",
      generateReport: "Générer Rapport"
    },
    guide: {
      title: "Guide Utilisateur",
      subtitle: "Bienvenue dans le système AURA. Ce guide présente les flux de travail principaux.",
      cards: {
        monitor: { title: "Surveiller", desc: "Suivi en temps réel des actifs critiques. Voir la télémétrie." },
        diagnostics: { title: "Diagnostics IA", desc: "Les modèles de prédiction de pannes fonctionnent en continu." },
        action: { title: "Action", desc: "Affectez des techniciens et planifiez la maintenance." }
      },
      workflow: {
        title: "Aperçu du Flux",
        step1: { title: "Alerte Système", desc: "Lorsqu'un seuil est dépassé, une alerte est générée." },
        step2: { title: "Investigation", desc: "Les opérateurs examinent le Jumeau Numérique." },
        step3: { title: "Résolution", desc: "Un ordre de travail est créé et des techniciens sont affectés." }
      },
      excelGuide: {
        title: "Format d'Import Excel",
        desc: "Pour importer des techniciens en masse, téléchargez un fichier Excel (.xlsx) avec les colonnes suivantes (en-tête optionnel) :",
        format: "Nom, Rôle, Numéro de Téléphone",
        example: "Jean Dupont, MECANIQUE, +212 600 000 000"
      }
    },
    settings: {
      title: "Paramètres Système",
      description: "Configurez vos préférences et l'environnement.",
      languageTitle: "Langue & Région",
      interfaceLang: "Langue de l'interface",
      langDesc: "Sélectionnez votre langue préférée pour le tableau de bord.",
      notifications: "Notifications",
      email: "Alertes Critiques (Email)",
      sms: "Résumé Quotidien (SMS)",
      updates: "Mises à jour Système"
    },
    // NEW REPORT TRANSLATIONS
    report: {
      title: "Rapport de Maintenance Prédictive",
      subtitle: "Détection d'Anomalies & Évaluation des Risques",
      generatedOn: "Généré le",
      page: "Page",
      confidential: "CONFIDENTIEL - USAGE INTERNE UNIQUEMENT",
      section1: "Informations sur l'Actif",
      assetId: "ID Actif",
      location: "Emplacement",
      model: "Modèle d'Équipement",
      installDate: "Date d'Installation",
      section2: "Contexte de l'Alerte",
      alertId: "ID Alerte",
      severity: "Niveau de Sévérité",
      detectedAt: "Heure de Détection",
      category: "Catégorie de Panne",
      section3: "Analyse Diagnostique IA",
      confidence: "Score de Confiance IA",
      primaryFactor: "Facteur de Risque Principal",
      diagnosisDetails: "Détails du Diagnostic",
      sensorTable: {
        header: "Instantané de Télémétrie",
        sensor: "Capteur",
        value: "Valeur",
        threshold: "Seuil",
        status: "Statut",
        normal: "Normal",
        warning: "Attention",
        critical: "Critique"
      },
      section4: "Actions Recommandées",
      actionTitle: "Instructions de Maintenance",
      techSkill: "Compétence Requise",
      estimatedTime: "Temps Est. de Réparation",
      disclaimer: "Ce rapport est généré par le moteur IA AURA basé sur la télémétrie en temps réel. Une vérification sur terrain est requise avant toute intervention."
    }
  }
};