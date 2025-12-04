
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
    sidebar: {
      mainMenu: "Main Menu",
      dashboard: "Dashboard",
      digitalTwin: "Condition Monitoring",
      alerts: "Alert",
      management: "Management",
      technicians: "Human Resources",
      breakdownHistory: "Breakdown History",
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
    overview: {
      online: "ONLINE",
      uptime: "Uptime",
      efficiency: "Efficiency",
      maintenance: "Maintenance",
      vibrations: "Vibrations",
      temperatures: "Temperatures",
      electrical: "Electrical",
      criticalMechanical: "Critical Mechanical Monitoring",
      thermalOverview: "Thermal Overview",
      powerMetrics: "Power & Load Metrics",
      motor: "Motor",
      opposite: "Opposite Side",
      motorCurrent: "Motor Current",
      damperOpening: "Damper Opening",
      manualAlerts: "Manual Alerts",
      noManualAlerts: "No manual alerts added",
      clickToAdd: "Click + to add an alert",
      failureType: "Failure Type",
      description: "Description",
      startTime: "Start Time",
      endTime: "End Time",
      add: "Add",
      cancel: "Cancel",
      creating: "Creating...",
      delete: "Delete",
      showAll: "Show All",
      hide: "Hide",
      manual: "MANUAL"
    },
    timeline: {
      vibrations: "Vibrations",
      temperatures: "Temperatures",
      currentDamper: "Current & Damper",
      mechanicalDesc: "Motor and opposite side vibration monitoring",
      processDesc: "Motor and opposite side temperature monitoring",
      electricalDesc: "Motor current and damper opening monitoring",
      liveStream: "Live Stream",
      pause: "Pause",
      resume: "Resume",
      timeRange: "Time Range",
      lastHour: "Last Hour",
      last6Hours: "Last 6 Hours",
      last24Hours: "Last 24 Hours",
      last7Days: "Last 7 Days",
      alertHistory: "Alert History",
      noAlerts: "No alerts detected",
      anomaly: "Anomaly",
      normal: "Normal",
      warning: "Warning",
      loading: "Loading data...",
      motorSide: "Motor Side",
      oppositeSide: "Opposite Side"
    },
    alerts: {
      title: "Alert Management",
      severity: "Severity",
      critical: "Critical",
      warning: "Warning",
      optimal: "Optimal",
      asset: "Asset",
      timestamp: "Timestamp",
      temperature: "Temperature",
      vibration: "Vibration",
      status: "Status",
      diagnosis: "AI Diagnosis",
      technician: "Technician",
      actions: "Actions",
      assign: "Assign",
      resolve: "Resolve",
      details: "Details",
      overheating: "Overheating",
      thermalLoad: "Thermal Load",
      nominal: "Nominal",
      pending: "Pending",
      assigned: "Assigned",
      resolved: "Resolved"
    },
    hr: {
      title: "Human Resources Management",
      upload: "Upload Excel",
      addTechnician: "Add Technician",
      search: "Search...",
      filter: "Filter",
      name: "Name",
      role: "Role",
      phone: "Phone",
      availability: "Availability",
      actions: "Actions",
      available: "Available",
      unavailable: "Unavailable",
      all: "All",
      edit: "Edit",
      delete: "Delete",
      save: "Save",
      cancel: "Cancel",
      confirm: "Confirm",
      deleteConfirm: "Are you sure you want to delete this technician?",
      bulkDeleteConfirm: "Are you sure you want to delete selected technicians?",
      firstName: "First Name",
      lastName: "Last Name",
      phoneNumber: "Phone Number",
      specialization: "Specialization",
      excelFormat: "Excel Format Example",
      dragDrop: "Drag & drop Excel file or click to browse",
      processing: "Processing..."
    },
    footer: {
      copyright: "© 2025",
      tagline: "Anomaly Understanding & Risk Assessment",
      poweredBy: "Powered by Predictive AI",
      builtBy: "Built by"
    },
    app: {
      generating: "Generating...",
      language: "Language",
      openMenu: "Open Menu",
      closeMenu: "Close Menu"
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
    sidebar: {
      mainMenu: "Menu Principal",
      dashboard: "Tableau de Bord",
      digitalTwin: "Monitoring Live",
      alerts: "Alert",
      management: "Gestion",
      technicians: "Ressources Humaines",
      breakdownHistory: "Historique de Panne",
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
      generateReport: "Générer le Rapport"
    },
    guide: {
      title: "Guide Utilisateur",
      subtitle: "Bienvenue dans le système de maintenance prédictive AURA. Ce guide présente les flux de travail principaux.",
      cards: {
        monitor: { title: "Surveiller", desc: "Suivi en temps réel des actifs critiques. Visualisez la télémétrie des capteurs en direct." },
        diagnostics: { title: "Diagnostics IA", desc: "Les modèles de prédiction de pannes automatisés fonctionnent en continu." },
        action: { title: "Action", desc: "Affectez des techniciens et planifiez les fenêtres de maintenance." }
      },
      workflow: {
        title: "Aperçu du Flux de Travail",
        step1: { title: "Alerte Système", desc: "Lorsqu'un seuil de capteur est dépassé, une alerte est générée." },
        step2: { title: "Investigation", desc: "Les opérateurs examinent la chronologie du Jumeau Numérique." },
        step3: { title: "Résolution", desc: "Un ordre de travail est créé et des techniciens sont affectés." }
      },
      excelGuide: {
        title: "Format d'Importation Excel",
        desc: "Pour importer des techniciens en masse, téléchargez un fichier Excel (.xlsx) avec les colonnes suivantes (en-tête optionnel) :",
        format: "Nom, Rôle, Numéro de Téléphone",
        example: "Jean Dupont, MECANIQUE, +212 600 000 000"
      }
    },
    settings: {
      title: "Paramètres Système",
      description: "Configurez vos préférences et l'environnement du tableau de bord.",
      languageTitle: "Langue et Région",
      interfaceLang: "Langue de l'Interface",
      langDesc: "Sélectionnez votre langue préférée pour le tableau de bord.",
      notifications: "Notifications",
      email: "Alertes Critiques (Email)",
      sms: "Résumé Quotidien (SMS)",
      updates: "Mises à Jour Système"
    },
    overview: {
      online: "EN LIGNE",
      uptime: "Temps de Fonctionnement",
      efficiency: "Efficacité",
      maintenance: "Maintenance",
      vibrations: "Vibrations",
      temperatures: "Températures",
      electrical: "Ampérage & Volets",
      criticalMechanical: "Surveillance Mécanique Critique",
      thermalOverview: "Vue d'Ensemble Thermique",
      powerMetrics: "Métriques de Puissance et Charge",
      motor: "Moteur",
      opposite: "Côté Opposé",
      motorCurrent: "Courant Moteur",
      damperOpening: "Ouverture Volets",
      manualAlerts: "Alertes Manuelles",
      noManualAlerts: "Aucune alerte manuelle ajoutée",
      clickToAdd: "Cliquez sur + pour ajouter une alerte",
      failureType: "Type de Panne",
      description: "Description",
      startTime: "Heure de Début",
      endTime: "Heure de Fin",
      add: "Ajouter",
      cancel: "Annuler",
      creating: "Création...",
      delete: "Supprimer",
      showAll: "Voir Tout",
      hide: "Masquer",
      manual: "MANUEL"
    },
    timeline: {
      vibrations: "Vibrations",
      temperatures: "Températures",
      currentDamper: "Courant et Volets",
      mechanicalDesc: "Surveillance des vibrations côté moteur et côté opposé",
      processDesc: "Surveillance des températures côté moteur et côté opposé",
      electricalDesc: "Surveillance du courant moteur et de l'ouverture des volets",
      liveStream: "Flux en Direct",
      pause: "Pause",
      resume: "Reprendre",
      timeRange: "Plage Horaire",
      lastHour: "Dernière Heure",
      last6Hours: "6 Dernières Heures",
      last24Hours: "24 Dernières Heures",
      last7Days: "7 Derniers Jours",
      alertHistory: "Historique des Alertes",
      noAlerts: "Aucune alerte détectée",
      anomaly: "Anomalie",
      normal: "Normal",
      warning: "Attention",
      loading: "Chargement des données...",
      motorSide: "Côté Moteur",
      oppositeSide: "Côté Opposé"
    },
    alerts: {
      title: "Gestion des Alertes",
      severity: "Sévérité",
      critical: "Critique",
      warning: "Attention",
      optimal: "Optimal",
      asset: "Actif",
      timestamp: "Horodatage",
      temperature: "Température",
      vibration: "Vibration",
      status: "Statut",
      diagnosis: "Diagnostic IA",
      technician: "Technicien",
      actions: "Actions",
      assign: "Affecter",
      resolve: "Résoudre",
      details: "Détails",
      overheating: "Surchauffe",
      thermalLoad: "Charge Thermique",
      nominal: "Nominal",
      pending: "En Attente",
      assigned: "Affecté",
      resolved: "Résolu"
    },
    hr: {
      title: "Gestion des Ressources Humaines",
      upload: "Télécharger Excel",
      addTechnician: "Ajouter un Technicien",
      search: "Rechercher...",
      filter: "Filtrer",
      name: "Nom",
      role: "Rôle",
      phone: "Téléphone",
      availability: "Disponibilité",
      actions: "Actions",
      available: "Disponible",
      unavailable: "Indisponible",
      all: "Tous",
      edit: "Modifier",
      delete: "Supprimer",
      save: "Enregistrer",
      cancel: "Annuler",
      confirm: "Confirmer",
      deleteConfirm: "Êtes-vous sûr de vouloir supprimer ce technicien ?",
      bulkDeleteConfirm: "Êtes-vous sûr de vouloir supprimer les techniciens sélectionnés ?",
      firstName: "Prénom",
      lastName: "Nom de Famille",
      phoneNumber: "Numéro de Téléphone",
      specialization: "Spécialisation",
      excelFormat: "Exemple de Format Excel",
      dragDrop: "Glissez-déposez le fichier Excel ou cliquez pour parcourir",
      processing: "Traitement..."
    },
    footer: {
      copyright: "© 2025",
      tagline: "Compréhension des Anomalies et Évaluation des Risques",
      poweredBy: "Propulsé par l'IA Prédictive",
      builtBy: "Développé par"
    },
    app: {
      generating: "Génération...",
      language: "Langue",
      openMenu: "Ouvrir le Menu",
      closeMenu: "Fermer le Menu"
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