
import React, { useState, useRef } from 'react';
import { UploadCloud, FileUp, Users, Phone, BadgeCheck, Search, Filter, Trash2, Edit } from 'lucide-react';

interface Technician {
  id: string;
  name: string;
  role: string;
  phone: string;
}

const HumanResources = () => {
  const [isDragging, setIsDragging] = useState(false);
  const fileInputRef = useRef<HTMLInputElement>(null);

  // 1. Data Structure Change: Removed 'status', kept Name, Role, Phone
  const [technicians, setTechnicians] = useState<Technician[]>([
    { id: 'T-101', name: 'Amine Harit', role: 'Electrical Systems', phone: '+212 600-123456' },
    { id: 'T-102', name: 'Sarah Bennani', role: 'Mechanical Diagnostics', phone: '+212 611-987654' },
    { id: 'T-103', name: 'Youssef En-Nesyri', role: 'Hydraulics', phone: '+212 622-456789' },
    { id: 'T-104', name: 'Hakim Ziyech', role: 'Control Units', phone: '+212 633-112233' },
    { id: 'T-105', name: 'Noura El Mutawakel', role: 'Safety Inspector', phone: '+212 644-998877' },
  ]);

  // --- 2. Functional CSV Upload Logic ---

  const handleFileUpload = (file: File) => {
    if (!file) return;

    // Validate file type (basic check)
    if (file.type !== 'text/csv' && !file.name.endsWith('.csv')) {
      alert('Please upload a valid CSV file.');
      return;
    }

    const reader = new FileReader();
    reader.onload = (e) => {
      const text = e.target?.result as string;
      if (!text) return;

      const lines = text.split('\n');
      const newTechs: Technician[] = [];

      // Parse CSV: Expecting Name, Role, Phone
      lines.forEach((line, index) => {
        // Skip empty lines
        if (!line.trim()) return;

        const cols = line.split(',');
        
        // Skip header if it looks like a header (contains "Name" in first col)
        if (index === 0 && cols[0].toLowerCase().includes('name')) return;

        // Ensure we have at least 3 columns
        if (cols.length >= 3) {
          const name = cols[0].trim();
          const role = cols[1].trim();
          const phone = cols[2].trim();

          if (name && role) {
            newTechs.push({
              id: `CSV-${Date.now()}-${index}`, // Generate unique ID
              name,
              role,
              phone
            });
          }
        }
      });

      if (newTechs.length > 0) {
        setTechnicians(prev => [...prev, ...newTechs]);
        alert(`Successfully imported ${newTechs.length} technicians.`);
      } else {
        alert('No valid data found. Please ensure CSV format is: Name, Role, Phone');
      }
    };

    reader.readAsText(file);
  };

  // --- Event Handlers ---

  const onDragOver = (e: React.DragEvent) => {
    e.preventDefault();
    setIsDragging(true);
  };

  const onDragLeave = () => {
    setIsDragging(false);
  };

  const onDrop = (e: React.DragEvent) => {
    e.preventDefault();
    setIsDragging(false);
    if (e.dataTransfer.files && e.dataTransfer.files.length > 0) {
      handleFileUpload(e.dataTransfer.files[0]);
      e.dataTransfer.clearData();
    }
  };

  const onFileSelect = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files && e.target.files.length > 0) {
      handleFileUpload(e.target.files[0]);
    }
    // Reset input value to allow selecting the same file again if needed
    if (fileInputRef.current) fileInputRef.current.value = '';
  };

  const handleDelete = (id: string) => {
    if (window.confirm('Are you sure you want to remove this technician?')) {
      setTechnicians(prev => prev.filter(t => t.id !== id));
    }
  };

  const handleEdit = (id: string) => {
    const tech = technicians.find(t => t.id === id);
    if (!tech) return;

    // Simple prompt-based editing (can be replaced with a modal later)
    const newName = window.prompt("Update Technician Name:", tech.name);
    if (newName === null) return; // Cancelled

    const newRole = window.prompt("Update Role:", tech.role);
    if (newRole === null) return;

    const newPhone = window.prompt("Update Phone Number:", tech.phone);
    if (newPhone === null) return;

    setTechnicians(prev => prev.map(t => 
      t.id === id 
        ? { ...t, name: newName || t.name, role: newRole || t.role, phone: newPhone || t.phone } 
        : t
    ));
  };

  return (
    <div className="max-w-6xl mx-auto space-y-8 animate-fade-in pb-10">
      
      {/* Header */}
      <div>
        <h1 className="text-2xl font-bold text-slate-900 dark:text-white tracking-tight">Human Resources</h1>
        <p className="text-slate-500 dark:text-slate-400 mt-1">Manage field technicians and shift schedules.</p>
      </div>

      {/* Section A: Upload Zone (Clickable & Functional) */}
      <div 
        className={`
          border-2 border-dashed rounded-xl p-10 flex flex-col items-center justify-center text-center transition-all cursor-pointer relative
          ${isDragging 
            ? 'border-ocp-green bg-green-50 dark:bg-green-900/10 scale-[1.01]' 
            : 'border-slate-300 dark:border-slate-600 bg-white dark:bg-ocp-cardDark hover:bg-slate-50 dark:hover:bg-slate-800/50'
          }
        `}
        onDragOver={onDragOver}
        onDragLeave={onDragLeave}
        onDrop={onDrop}
        onClick={() => fileInputRef.current?.click()}
      >
        <input 
          type="file" 
          ref={fileInputRef} 
          className="hidden" 
          accept=".csv" 
          onChange={onFileSelect}
        />
        
        <div className="p-4 bg-slate-100 dark:bg-slate-800 rounded-full mb-4 text-ocp-green">
          <UploadCloud size={32} />
        </div>
        <h3 className="text-lg font-bold text-slate-900 dark:text-white">Upload Technician Roster</h3>
        <p className="text-slate-500 dark:text-slate-400 mt-1 mb-4 max-w-sm text-sm">
          Drag & Drop a CSV file here, or click to browse.<br/>
          <span className="text-xs text-slate-400">(Format: Name, Role, Phone)</span>
        </p>
        <button className="px-5 py-2 bg-ocp-green hover:bg-green-700 text-white text-sm font-bold rounded-lg shadow-sm transition-all flex items-center gap-2 pointer-events-none">
          <FileUp size={16} /> Select File
        </button>
      </div>

      {/* Section B: Technician Table */}
      <div className="bg-white dark:bg-ocp-cardDark rounded-xl shadow-sm border border-slate-200 dark:border-slate-700 overflow-hidden">
        
        {/* Table Toolbar */}
        <div className="px-6 py-4 border-b border-slate-100 dark:border-slate-700 flex flex-col sm:flex-row justify-between items-center gap-4">
          <h3 className="font-bold text-slate-800 dark:text-white flex items-center gap-2">
            <Users size={18} /> Active Technicians ({technicians.length})
          </h3>
          <div className="flex gap-2 w-full sm:w-auto">
             <div className="relative flex-1 sm:flex-none">
                <Search className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400" size={14} />
                <input 
                  type="text" 
                  placeholder="Search name..." 
                  className="pl-9 pr-4 py-2 bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-600 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-ocp-green/50 w-full"
                />
             </div>
             <button className="p-2 border border-slate-200 dark:border-slate-600 rounded-lg text-slate-500 hover:bg-slate-50 dark:hover:bg-slate-800">
               <Filter size={16} />
             </button>
          </div>
        </div>

        {/* Table Content */}
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="bg-slate-50/50 dark:bg-slate-800/30 text-slate-500 dark:text-slate-400 font-medium border-b border-slate-100 dark:border-slate-700">
              <tr>
                <th className="px-6 py-4">Technician Name</th>
                <th className="px-6 py-4">Role</th>
                <th className="px-6 py-4">Phone Number</th>
                <th className="px-6 py-4 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-50 dark:divide-slate-700/30">
              {technicians.length === 0 ? (
                <tr>
                  <td colSpan={4} className="px-6 py-8 text-center text-slate-400">
                    No technicians found. Upload a CSV to add staff.
                  </td>
                </tr>
              ) : (
                technicians.map((tech) => (
                  <tr key={tech.id} className="hover:bg-slate-50 dark:hover:bg-slate-800/50 transition-colors group">
                    <td className="px-6 py-4">
                      <div className="flex items-center gap-3">
                        <div className="w-8 h-8 rounded-full bg-slate-200 dark:bg-slate-700 flex items-center justify-center text-xs font-bold text-slate-600 dark:text-slate-300">
                          {tech.name.charAt(0)}
                        </div>
                        <div>
                          <p className="font-bold text-slate-900 dark:text-white">{tech.name}</p>
                          <p className="text-xs text-slate-400">ID: {tech.id.length > 8 ? 'EXT-CSV' : tech.id}</p>
                        </div>
                      </div>
                    </td>
                    <td className="px-6 py-4">
                      <span className="inline-flex items-center gap-1 px-2.5 py-1 bg-slate-100 dark:bg-slate-800 text-slate-700 dark:text-slate-300 rounded-md text-xs font-bold border border-slate-200 dark:border-slate-700">
                        <BadgeCheck size={12} className="text-ocp-green" /> {tech.role}
                      </span>
                    </td>
                    <td className="px-6 py-4 text-slate-600 dark:text-slate-400 font-mono">
                      <div className="flex items-center gap-2">
                        <Phone size={14} className="text-slate-400" /> {tech.phone}
                      </div>
                    </td>
                    <td className="px-6 py-4 text-right">
                      <div className="flex items-center justify-end gap-2">
                        <button 
                          onClick={() => handleEdit(tech.id)}
                          className="p-2 text-slate-400 hover:text-blue-600 hover:bg-blue-50 dark:hover:bg-blue-900/20 rounded-lg transition-colors"
                          title="Modify Details"
                        >
                          <Edit size={16} />
                        </button>
                        <button 
                          onClick={() => handleDelete(tech.id)}
                          className="p-2 text-slate-400 hover:text-red-600 hover:bg-red-50 dark:hover:bg-red-900/20 rounded-lg transition-colors"
                          title="Remove Technician"
                        >
                          <Trash2 size={16} />
                        </button>
                      </div>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};

export default HumanResources;
