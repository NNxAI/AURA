
import React, { useState, useRef, useEffect } from 'react';

import { Link } from 'react-router-dom';
import { UploadCloud, FileUp, Users, Phone, BadgeCheck, Search, Filter, Trash2, Edit, CheckSquare, Square, CheckCircle, XCircle } from 'lucide-react';
import { getTechnicians, createTechnician, updateTechnician, deleteTechnician, Technician as APITechnician } from '../utils/api';
import Toast from '../components/Toast';
import excelExampleImg from '../assets/excel_example.png';
import { read, utils } from 'xlsx';

interface Technician {
  id: string;
  name: string;
  role: string;
  phone: string;
  available: boolean;
}

const HumanResources = () => {
  const [isDragging, setIsDragging] = useState(false);
  const fileInputRef = useRef<HTMLInputElement>(null);
  const tableContainerRef = useRef<HTMLDivElement>(null);
  const topScrollRef = useRef<HTMLDivElement>(null);
  const [loading, setLoading] = useState(true);

  // Fetch technicians from backend
  const [technicians, setTechnicians] = useState<Technician[]>([]);
  const [filteredTechnicians, setFilteredTechnicians] = useState<Technician[]>([]);

  // Search and filter states
  const [searchQuery, setSearchQuery] = useState('');
  const [roleFilter, setRoleFilter] = useState<string>('all');
  const [availabilityFilter, setAvailabilityFilter] = useState<'all' | 'available' | 'unavailable'>('all');
  const [showFilterDropdown, setShowFilterDropdown] = useState(false);
  const [customRole, setCustomRole] = useState(''); // For manual add
  const [editCustomRole, setEditCustomRole] = useState(''); // For edit

  // Multi-select states
  const [selectedIds, setSelectedIds] = useState<Set<string>>(new Set());
  const [selectAll, setSelectAll] = useState(false);

  // Modal states
  const [showDeleteModal, setShowDeleteModal] = useState(false);
  const [itemToDelete, setItemToDelete] = useState<string | null>(null);
  const [isBulkDelete, setIsBulkDelete] = useState(false);
  const [showEditModal, setShowEditModal] = useState(false);
  const [editingTech, setEditingTech] = useState<Technician | null>(null);
  const [showDetailsModal, setShowDetailsModal] = useState(false);
  const [selectedTech, setSelectedTech] = useState<Technician | null>(null);
  const [showExampleModal, setShowExampleModal] = useState(false);
  const [toast, setToast] = useState<{ message: string; type: 'success' | 'error' } | null>(null);

  useEffect(() => {
    const fetchTechnicians = async () => {
      try {
        const data = await getTechnicians();
        // Transform API data to component format
        const transformed: Technician[] = data.map((tech) => ({
          id: tech.id?.toString() || 'N/A',
          name: `${tech.first_name} ${tech.last_name}`,
          role: tech.specialization,
          phone: tech.phone_number,
          available: tech.available ?? true,
        }));
        setTechnicians(transformed);
        setFilteredTechnicians(transformed);
      } catch (error) {
        console.error('Failed to fetch technicians:', error);
      } finally {
        setLoading(false);
      }
    };

    fetchTechnicians();
  }, []);

  // Apply search and filter
  useEffect(() => {
    let result = [...technicians];

    // Apply search filter
    if (searchQuery.trim()) {
      result = result.filter(tech =>
        tech.name.toLowerCase().includes(searchQuery.toLowerCase()) ||
        tech.phone.includes(searchQuery)
      );
    }

    // Apply role filter
    if (roleFilter !== 'all') {
      result = result.filter(tech => tech.role === roleFilter);
    }

    // Apply availability filter
    if (availabilityFilter !== 'all') {
      const isAvailable = availabilityFilter === 'available';
      result = result.filter(tech => tech.available === isAvailable);
    }

    setFilteredTechnicians(result);
    setSelectedIds(new Set()); // Clear selection when filter changes
    setSelectAll(false);
    setSelectAll(false);
  }, [searchQuery, roleFilter, availabilityFilter, technicians]);

  // Sync top scrollbar width and position
  useEffect(() => {
    const syncWidth = () => {
      if (tableContainerRef.current && topScrollRef.current) {
        const tableWidth = tableContainerRef.current.scrollWidth;
        const spacer = topScrollRef.current.firstElementChild as HTMLDivElement;
        if (spacer) {
          spacer.style.width = `${tableWidth}px`;
        }
      }
    };

    syncWidth();
    window.addEventListener('resize', syncWidth);
    return () => window.removeEventListener('resize', syncWidth);
  }, [technicians, filteredTechnicians]);

  const handleTableScroll = (e: React.UIEvent<HTMLDivElement>) => {
    if (topScrollRef.current) {
      topScrollRef.current.scrollLeft = e.currentTarget.scrollLeft;
    }
  };

  const handleTopScroll = (e: React.UIEvent<HTMLDivElement>) => {
    if (tableContainerRef.current) {
      tableContainerRef.current.scrollLeft = e.currentTarget.scrollLeft;
    }
  };

  // Get unique roles for filter dropdown
  const uniqueRoles = Array.from(new Set(technicians.map(t => t.role)));

  // --- Multi-select handlers ---
  const handleSelectAll = () => {
    if (selectAll) {
      setSelectedIds(new Set());
    } else {
      setSelectedIds(new Set(filteredTechnicians.map(t => t.id)));
    }
    setSelectAll(!selectAll);
  };

  const handleSelectOne = (id: string) => {
    const newSelected = new Set(selectedIds);
    if (newSelected.has(id)) {
      newSelected.delete(id);
    } else {
      newSelected.add(id);
    }
    setSelectedIds(newSelected);
    setSelectAll(newSelected.size === filteredTechnicians.length && filteredTechnicians.length > 0);
  };

  const handleBulkDelete = () => {
    if (selectedIds.size === 0) return;
    setIsBulkDelete(true);
    setShowDeleteModal(true);
  };

  const handleDelete = (id: string) => {
    setItemToDelete(id);
    setIsBulkDelete(false);
    setShowDeleteModal(true);
  };

  const confirmDelete = async () => {
    try {
      if (isBulkDelete) {
        const count = selectedIds.size;
        await Promise.all(
          Array.from(selectedIds).map(id => {
            const numId = parseInt(id);
            if (isNaN(numId)) return Promise.resolve();
            return deleteTechnician(numId);
          })
        );

        // Refresh list
        const data = await getTechnicians();
        const transformed: Technician[] = data.map((tech) => ({
          id: tech.id?.toString() || 'N/A',
          name: `${tech.first_name} ${tech.last_name}`,
          role: tech.specialization,
          phone: tech.phone_number,
          available: tech.available ?? true,
        }));
        setTechnicians(transformed);
        setSelectedIds(new Set());
        setSelectAll(false);
        setSuccessMessage(`Successfully deleted ${count} technician${count > 1 ? 's' : ''}`);
        setShowSuccessModal(true);
      } else if (itemToDelete) {
        const numId = parseInt(itemToDelete);
        if (!isNaN(numId)) {
          await deleteTechnician(numId);
          setTechnicians(prev => prev.filter(t => t.id !== itemToDelete));
          setSuccessMessage('Technician deleted successfully');
          setShowSuccessModal(true);
        }
      }
    } catch (error) {
      console.error('Failed to delete:', error);
      setToast({ message: 'Failed to delete. Please try again.', type: 'error' });
    } finally {
      setShowDeleteModal(false);
      setItemToDelete(null);
      setIsBulkDelete(false);
    }
  };

  // Helper to validate phone numbers
  const validatePhone = (phone: string): boolean => {
    // Removes spaces, dashes, etc. for checking
    const cleanPhone = phone.replace(/[\s\-\(\)\.]/g, '');

    // Just check if it contains digits, optionally starting with +
    return /^\+?\d+$/.test(cleanPhone);
  };

  // --- Excel Upload Logic ---
  const handleFileUpload = async (file: File) => {
    if (!file) return;

    if (!file.name.endsWith('.xlsx') && !file.name.endsWith('.xls')) {
      setToast({ message: 'Please upload a valid Excel file (.xlsx or .xls).', type: 'error' });
      return;
    }

    const reader = new FileReader();
    reader.onload = async (e) => {
      const data = e.target?.result;
      if (!data) return;

      try {
        const workbook = read(data, { type: 'array' });
        const sheetName = workbook.SheetNames[0];
        const worksheet = workbook.Sheets[sheetName];
        const jsonData = utils.sheet_to_json(worksheet, { header: 1 }) as any[][];

        const promises = [];
        let successCount = 0;

        // Skip header row if it exists
        const startIndex = (jsonData.length > 0 && (jsonData[0][0]?.toString().toLowerCase().includes('name') || jsonData[0][0]?.toString().toLowerCase().includes('nom'))) ? 1 : 0;

        for (let i = startIndex; i < jsonData.length; i++) {
          const row = jsonData[i];
          if (!row || row.length < 3) continue;

          const name = row[0]?.toString().trim();
          const roleRaw = row[1]?.toString().trim().toUpperCase();
          const phone = row[2]?.toString().trim();

          if (!name || !roleRaw || !phone) continue;

          // Validate phone
          if (!validatePhone(phone)) {
            console.warn(`Skipping ${name}: Invalid phone number ${phone}`);
            continue; // Skip invalid phone numbers
          }

          const nameParts = name.split(' ');
          const firstName = nameParts[0];
          const lastName = nameParts.slice(1).join(' ') || 'Unknown';

          // Map common role names to backend enums
          let role = roleRaw;
          if (role.includes('MECH') || role.includes('MÉC')) role = 'MECANIQUE';
          else if (role.includes('ELEC')) role = 'ELECTRIQUE';
          else if (role.includes('HYDR')) role = 'HYDRAULIQUE';
          else if (role.includes('AUTO')) role = 'AUTOMATISME';
          else if (role.includes('SUPER') || role.includes('CHEF')) role = 'SUPERVISEUR';

          // Default to MECANIQUE if unknown, to prevent failure
          const validRoles = ['MECANIQUE', 'ELECTRIQUE', 'HYDRAULIQUE', 'AUTOMATISME', 'SUPERVISEUR'];
          if (!validRoles.includes(role)) {
            // Allow custom roles from Excel
            // console.warn(`Unknown role "${roleRaw}", defaulting to MECANIQUE`);
            // role = 'MECANIQUE';
          }

          const techData = {
            first_name: firstName,
            last_name: lastName,
            specialization: role as any,
            phone_number: phone,
            email: `${firstName.toLowerCase()}.${lastName.toLowerCase().replace(/\s+/g, '')}@ocp.ma`,
            available: true
          };

          promises.push(
            createTechnician(techData)
              .then(() => successCount++)
              .catch(err => {
                console.error(`Failed to add ${firstName} ${lastName}:`, err);
                return Promise.reject(err);
              })
          );
        }

        if (promises.length > 0) {
          setLoading(true);
          const results = await Promise.allSettled(promises);
          const failures = results.filter(r => r.status === 'rejected').length;

          // Refresh list from backend
          const data = await getTechnicians();
          const transformed: Technician[] = data.map((tech) => ({
            id: tech.id?.toString() || 'N/A',
            name: `${tech.first_name} ${tech.last_name}`,
            role: tech.specialization,
            phone: tech.phone_number,
            available: tech.available ?? true,
          }));
          setTechnicians(transformed);
          setLoading(false);

          if (failures > 0) {
            setToast({ message: `Imported ${successCount} technicians. ${failures} failed. Check console.`, type: 'error' });
          } else {
            setSuccessMessage(`Successfully imported ${successCount} technicians.`);
            setShowSuccessModal(true);
          }
        } else {
          setToast({ message: 'No valid data found. Check Excel format.', type: 'error' });
        }
      } catch (error) {
        console.error('Error parsing Excel file:', error);
        setToast({ message: 'Failed to parse Excel file.', type: 'error' });
      }
    };

    reader.readAsArrayBuffer(file);
  };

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
    if (fileInputRef.current) fileInputRef.current.value = '';
  };



  const handleEdit = (id: string) => {
    const tech = technicians.find(t => t.id === id);
    if (tech) {
      setEditingTech(tech);
      // Check if role is standard
      const standardRoles = ['MECANIQUE', 'ELECTRIQUE', 'HYDRAULIQUE', 'AUTOMATISME', 'SUPERVISEUR'];
      if (!standardRoles.includes(tech.role)) {
        setEditCustomRole(tech.role);
      } else {
        setEditCustomRole('');
      }
      setShowEditModal(true);
    }
  };

  const handleEditSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!editingTech) return;

    try {
      if (!validatePhone(editingTech.phone)) {
        setToast({ message: 'Invalid phone number. Must contain only digits.', type: 'error' });
        return;
      }

      const nameParts = editingTech.name.trim().split(/\s+/);
      if (nameParts.length < 2) {
        setToast({ message: 'Please enter both first and last name.', type: 'error' });
        return;
      }
      const firstName = nameParts[0];
      const lastName = nameParts.slice(1).join(' ');

      const finalRole = editingTech.role === 'OTHER' ? editCustomRole : editingTech.role;
      if (!finalRole) {
        setToast({ message: 'Please specify the role', type: 'error' });
        return;
      }

      const numId = parseInt(editingTech.id);
      if (!isNaN(numId)) {
        await updateTechnician(numId, {
          first_name: firstName,
          last_name: lastName,
          specialization: finalRole as any,
          phone_number: editingTech.phone,
          available: editingTech.available
        });

        // Refresh list
        const data = await getTechnicians();
        const transformed: Technician[] = data.map((tech) => ({
          id: tech.id?.toString() || 'N/A',
          name: `${tech.first_name} ${tech.last_name}`,
          role: tech.specialization,
          phone: tech.phone_number,
          available: tech.available ?? true,
        }));
        setTechnicians(transformed);
        setToast({ message: 'Technician updated successfully', type: 'success' });

        // Only close on success
        setShowEditModal(false);
        setEditingTech(null);
      }
    } catch (error) {
      console.error('Failed to update:', error);
      setToast({ message: 'Failed to update. Please try again.', type: 'error' });
    }
  };

  const toggleAvailability = async (tech: Technician) => {
    try {
      const numId = parseInt(tech.id);
      if (isNaN(numId)) return;

      const newStatus = !tech.available;

      // Optimistic update
      setTechnicians(prev => prev.map(t =>
        t.id === tech.id ? { ...t, available: newStatus } : t
      ));

      await updateTechnician(numId, { available: newStatus });
      setToast({ message: `Technician marked as ${newStatus ? 'Available' : 'Unavailable'}`, type: 'success' });
    } catch (error) {
      console.error('Failed to update availability:', error);
      // Revert on failure
      setTechnicians(prev => prev.map(t =>
        t.id === tech.id ? { ...t, available: !tech.available } : t
      ));
      setToast({ message: 'Failed to update availability', type: 'error' });
    }
  };

  // --- Manual Add Logic ---
  const [showAddModal, setShowAddModal] = useState(false);
  const [newTech, setNewTech] = useState({
    firstName: '',
    lastName: '',
    role: 'MECANIQUE',
    phone: '',
    email: '',
    available: true
  });

  // Success Modal State
  const [showSuccessModal, setShowSuccessModal] = useState(false);
  const [successMessage, setSuccessMessage] = useState('');

  const handleAddSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newTech.firstName || !newTech.lastName || !newTech.phone) {
      setToast({ message: 'Please fill in all required fields', type: 'error' });
      return;
    }

    if (!validatePhone(newTech.phone)) {
      setToast({ message: 'Invalid phone number. Must contain only digits.', type: 'error' });
      return;
    }

    const finalRole = newTech.role === 'OTHER' ? customRole : newTech.role;
    if (!finalRole) {
      setToast({ message: 'Please specify the role', type: 'error' });
      return;
    }

    try {
      await createTechnician({
        first_name: newTech.firstName,
        last_name: newTech.lastName,
        specialization: finalRole as any,
        phone_number: newTech.phone,
        email: newTech.email || `${newTech.firstName.toLowerCase()}.${newTech.lastName.toLowerCase()}@ocp.ma`,
        available: newTech.available
      });

      // Refresh list
      const data = await getTechnicians();
      const transformed: Technician[] = data.map((tech) => ({
        id: tech.id?.toString() || 'N/A',
        name: `${tech.first_name} ${tech.last_name}`,
        role: tech.specialization,
        phone: tech.phone_number,
        available: tech.available ?? true,
      }));
      setTechnicians(transformed);

      setShowAddModal(false);
      setNewTech({ firstName: '', lastName: '', role: 'MECANIQUE', phone: '', email: '', available: true });
      setSuccessMessage('Technician added successfully!');
      setShowSuccessModal(true);
    } catch (error) {
      console.error('Failed to add technician:', error);
      setToast({ message: 'Failed to add technician. Please try again.', type: 'error' });
    }
  };

  return (
    <div className="max-w-6xl mx-auto space-y-8 animate-fade-in pb-10">

      {/* Header */}
      <div className="flex justify-between items-end">
        <div>
          <h1 className="text-2xl font-bold text-slate-900 dark:text-white tracking-tight">Human Resources</h1>
          <p className="text-slate-500 dark:text-slate-400 mt-1">Manage field technicians.</p>
        </div>
        <button
          onClick={() => setShowAddModal(true)}
          className="px-4 py-2 bg-ocp-green hover:bg-green-700 text-white font-bold rounded-lg shadow-sm transition-all flex items-center gap-2"
        >
          <Users size={18} /> Add Technician
        </button>
      </div>

      {/* Section A: Upload Zone */}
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
          accept=".xlsx, .xls"
          onChange={onFileSelect}
        />

        <div className="p-4 bg-slate-100 dark:bg-slate-800 rounded-full mb-4 text-ocp-green">
          <UploadCloud size={32} />
        </div>
        <h3 className="text-lg font-bold text-slate-900 dark:text-white">Upload Technicians List</h3>
        <p className="text-slate-500 dark:text-slate-400 mt-1 mb-4 max-w-sm text-sm">
          Drag & Drop an Excel file here, or click to browse.<br />
          <button
            onClick={(e) => { e.stopPropagation(); setShowExampleModal(true); }}
            className="text-xs text-ocp-green hover:underline mt-1 inline-block bg-transparent border-none cursor-pointer"
          >
            View example format
          </button>
        </p>
        <button className="px-5 py-2 bg-ocp-green hover:bg-green-700 text-white text-sm font-bold rounded-lg shadow-sm transition-all flex items-center gap-2 pointer-events-none">
          <FileUp size={16} /> Select File
        </button>
      </div>

      {/* Section B: Technician Table */}
      <div className="bg-white dark:bg-ocp-cardDark rounded-xl shadow-sm border border-slate-200 dark:border-slate-700">

        {/* Table Toolbar */}
        <div className="px-6 py-4 border-b border-slate-100 dark:border-slate-700 flex flex-col sm:flex-row justify-between items-center gap-4">
          <h3 className="font-bold text-slate-800 dark:text-white flex items-center gap-2">
            <Users size={18} /> Technicians ({filteredTechnicians.length})
          </h3>
          <div className="flex gap-2 w-full sm:w-auto">
            <div className="relative flex-1 sm:flex-none">
              <Search className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400" size={14} />
              <input
                type="text"
                placeholder="Search name or phone..."
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                className="pl-9 pr-4 py-2 bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-600 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-ocp-green/50 w-full"
              />
            </div>
            <div className="relative">
              <button
                onClick={() => setShowFilterDropdown(!showFilterDropdown)}
                className="p-2 border border-slate-200 dark:border-slate-600 rounded-lg text-slate-500 hover:bg-slate-50 dark:hover:bg-slate-800 flex items-center gap-1"
              >
                <Filter size={16} />
                {roleFilter !== 'all' && <span className="w-2 h-2 bg-ocp-green rounded-full"></span>}
              </button>
              {showFilterDropdown && (
                <div className="absolute right-0 mt-2 w-56 bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded-lg shadow-lg z-10 max-h-80 overflow-y-auto">
                  <div className="p-2 border-b border-slate-100 dark:border-slate-700">
                    <p className="px-3 py-1 text-xs font-bold text-slate-400 uppercase">Status</p>
                    <button
                      onClick={() => { setAvailabilityFilter('all'); setShowFilterDropdown(false); }}
                      className={`w-full text-left px-3 py-2 rounded text-sm ${availabilityFilter === 'all' ? 'bg-ocp-green text-white' : 'hover:bg-slate-100 dark:hover:bg-slate-700'}`}
                    >
                      All Statuses
                    </button>
                    <button
                      onClick={() => { setAvailabilityFilter('available'); setShowFilterDropdown(false); }}
                      className={`w-full text-left px-3 py-2 rounded text-sm ${availabilityFilter === 'available' ? 'bg-ocp-green text-white' : 'hover:bg-slate-100 dark:hover:bg-slate-700'}`}
                    >
                      Available
                    </button>
                    <button
                      onClick={() => { setAvailabilityFilter('unavailable'); setShowFilterDropdown(false); }}
                      className={`w-full text-left px-3 py-2 rounded text-sm ${availabilityFilter === 'unavailable' ? 'bg-ocp-green text-white' : 'hover:bg-slate-100 dark:hover:bg-slate-700'}`}
                    >
                      Unavailable
                    </button>
                  </div>
                  <div className="p-2">
                    <p className="px-3 py-1 text-xs font-bold text-slate-400 uppercase">Role</p>
                    <button
                      onClick={() => { setRoleFilter('all'); setShowFilterDropdown(false); }}
                      className={`w-full text-left px-3 py-2 rounded text-sm ${roleFilter === 'all' ? 'bg-ocp-green text-white' : 'hover:bg-slate-100 dark:hover:bg-slate-700'}`}
                    >
                      All Roles
                    </button>
                    {uniqueRoles.map(role => (
                      <button
                        key={role}
                        onClick={() => { setRoleFilter(role); setShowFilterDropdown(false); }}
                        className={`w-full text-left px-3 py-2 rounded text-sm ${roleFilter === role ? 'bg-ocp-green text-white' : 'hover:bg-slate-100 dark:hover:bg-slate-700'}`}
                      >
                        {role}
                      </button>
                    ))}
                  </div>
                </div>
              )}
            </div>
          </div>
        </div>

        {/* Bulk Actions Bar */}
        {selectedIds.size > 0 && (
          <div className="px-6 py-3 bg-blue-50 dark:bg-blue-900/20 border-b border-blue-100 dark:border-blue-800 flex items-center justify-between">
            <span className="text-sm font-medium text-blue-700 dark:text-blue-300">
              {selectedIds.size} technician{selectedIds.size > 1 ? 's' : ''} selected
            </span>
            <button
              onClick={handleBulkDelete}
              className="px-4 py-2 bg-red-600 hover:bg-red-700 text-white text-sm font-bold rounded-lg transition-colors flex items-center gap-2"
            >
              <Trash2 size={16} /> Delete Selected
            </button>
          </div>
        )}

        {/* Table Content */}
        {/* Table Content */}
        <div
          ref={tableContainerRef}
          id="table-container"
          className="overflow-x-auto"
          onScroll={handleTableScroll}
        >
          <table className="w-full text-left text-sm min-w-[1000px]">
            <thead className="bg-slate-50/50 dark:bg-slate-800/30 text-slate-500 dark:text-slate-400 font-medium border-b border-slate-100 dark:border-slate-700">
              <tr>
                <th className="px-6 py-4 w-12 cursor-pointer" onClick={handleSelectAll}>
                  <div className="text-slate-600 dark:text-slate-300 flex items-center justify-center">
                    {selectAll ? <CheckSquare size={18} /> : <Square size={18} />}
                  </div>
                </th>
                <th className="px-6 py-4">Technician Name</th>
                <th className="px-6 py-4">Role</th>
                <th className="px-6 py-4">Status</th>
                <th className="px-6 py-4">Phone Number</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-50 dark:divide-slate-700/30">
              {loading ? (
                <tr>
                  <td colSpan={5} className="px-6 py-8 text-center text-slate-400">
                    Loading technicians...
                  </td>
                </tr>
              ) : filteredTechnicians.length === 0 ? (
                <tr>
                  <td colSpan={5} className="px-6 py-8 text-center text-slate-400">
                    {searchQuery || roleFilter !== 'all'
                      ? 'No technicians match your search criteria.'
                      : 'No technicians found. Add one manually or upload an xlsx.'}
                  </td>
                </tr>
              ) : (
                filteredTechnicians.map((tech) => (
                  <tr
                    key={tech.id}
                    className="hover:bg-slate-50 dark:hover:bg-slate-800/50 transition-colors group cursor-pointer"
                    onClick={() => { setSelectedTech(tech); setShowDetailsModal(true); }}
                  >
                    <td className="px-6 py-4 cursor-pointer" onClick={(e) => { e.stopPropagation(); handleSelectOne(tech.id); }}>
                      <div className="text-slate-600 dark:text-slate-300 flex items-center justify-center">
                        {selectedIds.has(tech.id) ? <CheckSquare size={18} className="text-ocp-green" /> : <Square size={18} />}
                      </div>
                    </td>
                    <td className="px-6 py-4">
                      <div className="flex items-center gap-3">
                        <div className="w-8 h-8 rounded-full bg-slate-200 dark:bg-slate-700 flex items-center justify-center text-xs font-bold text-slate-600 dark:text-slate-300">
                          {tech.name.charAt(0)}
                        </div>
                        <div>
                          <p className="font-bold text-slate-900 dark:text-white">{tech.name}</p>
                        </div>
                      </div>
                    </td>
                    <td className="px-6 py-4">
                      <span className="inline-flex items-center gap-1 px-2.5 py-1 bg-slate-100 dark:bg-slate-800 text-slate-700 dark:text-slate-300 rounded-md text-xs font-bold border border-slate-200 dark:border-slate-700">
                        <BadgeCheck size={12} className="text-ocp-green" /> {tech.role}
                      </span>
                    </td>
                    <td className="px-6 py-4" onClick={(e) => e.stopPropagation()}>
                      <button
                        onClick={(e) => { e.stopPropagation(); toggleAvailability(tech); }}
                        className="focus:outline-none hover:opacity-80 transition-opacity"
                        title="Click to toggle availability"
                      >
                        {tech.available ? (
                          <span className="inline-flex items-center gap-1 px-2.5 py-1 bg-green-100 dark:bg-green-900/30 text-green-700 dark:text-green-300 rounded-full text-xs font-bold">
                            <CheckCircle size={12} /> Available
                          </span>
                        ) : (
                          <span className="inline-flex items-center gap-1 px-2.5 py-1 bg-slate-100 dark:bg-slate-800 text-slate-500 dark:text-slate-400 rounded-full text-xs font-bold">
                            <XCircle size={12} /> Unavailable
                          </span>
                        )}
                      </button>
                    </td>
                    <td className="px-6 py-4 text-slate-600 dark:text-slate-400 font-mono">
                      <div className="flex items-center gap-2">
                        <Phone size={14} className="text-slate-400" /> {tech.phone}
                      </div>
                    </td>

                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>

        {/* Floating Bottom Scrollbar */}
        <div className="fixed bottom-0 left-0 right-0 z-40 flex justify-center pointer-events-none">
          <div className="w-full max-w-6xl pointer-events-auto">
            <div
              ref={topScrollRef}
              className="overflow-x-auto bg-white/90 dark:bg-ocp-cardDark/90 backdrop-blur-sm border-t border-slate-200 dark:border-slate-700 py-1"
              onScroll={handleTopScroll}
            >
              <div className="h-2"></div>
            </div>
          </div>
        </div>
      </div>

      {/* Add Technician Modal */}
      {showAddModal && (
        <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-[80] p-4">
          <div className="bg-white dark:bg-ocp-cardDark rounded-xl shadow-xl w-full max-w-md overflow-hidden">
            <div className="px-6 py-4 border-b border-slate-100 dark:border-slate-700 flex justify-between items-center">
              <h3 className="text-lg font-bold text-slate-900 dark:text-white">Add New Technician</h3>
              <button onClick={() => setShowAddModal(false)} className="text-slate-400 hover:text-slate-600">
                &times;
              </button>
            </div>
            <form onSubmit={handleAddSubmit} className="p-6 space-y-4">
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="block text-xs font-bold text-slate-500 mb-1">First Name</label>
                  <input
                    type="text"
                    required
                    className="w-full px-3 py-2 bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-600 rounded-lg text-sm"
                    value={newTech.firstName}
                    onChange={e => setNewTech({ ...newTech, firstName: e.target.value })}
                  />
                </div>
                <div>
                  <label className="block text-xs font-bold text-slate-500 mb-1">Last Name</label>
                  <input
                    type="text"
                    required
                    className="w-full px-3 py-2 bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-600 rounded-lg text-sm"
                    value={newTech.lastName}
                    onChange={e => setNewTech({ ...newTech, lastName: e.target.value })}
                  />
                </div>
              </div>

              <div>
                <label className="block text-xs font-bold text-slate-500 mb-1">Role / Specialization</label>
                <select
                  className="w-full px-3 py-2 bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-600 rounded-lg text-sm"
                  value={newTech.role === 'OTHER' || !['MECANIQUE', 'ELECTRIQUE', 'HYDRAULIQUE', 'AUTOMATISME', 'SUPERVISEUR'].includes(newTech.role) ? 'OTHER' : newTech.role}
                  onChange={e => setNewTech({ ...newTech, role: e.target.value })}
                >
                  <option value="MECANIQUE">MECANIQUE</option>
                  <option value="ELECTRIQUE">ELECTRIQUE</option>
                  <option value="HYDRAULIQUE">HYDRAULIQUE</option>
                  <option value="AUTOMATISME">AUTOMATISME</option>
                  <option value="SUPERVISEUR">SUPERVISEUR</option>
                  <option value="OTHER">Other (Specify)</option>
                </select>
                {(newTech.role === 'OTHER') && (
                  <input
                    type="text"
                    placeholder="Enter custom role"
                    className="w-full mt-2 px-3 py-2 bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-600 rounded-lg text-sm"
                    value={customRole}
                    onChange={e => setCustomRole(e.target.value)}
                  />
                )}
              </div>

              <div>
                <label className="block text-xs font-bold text-slate-500 mb-1">Phone Number</label>
                <input
                  type="text"
                  required
                  placeholder="+212 6..."
                  className="w-full px-3 py-2 bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-600 rounded-lg text-sm"
                  value={newTech.phone}
                  onChange={e => setNewTech({ ...newTech, phone: e.target.value })}
                />
              </div>

              <div className="flex items-center gap-2">
                <input
                  type="checkbox"
                  id="available"
                  className="w-4 h-4 text-ocp-green rounded border-slate-300 focus:ring-ocp-green"
                  checked={newTech.available}
                  onChange={e => setNewTech({ ...newTech, available: e.target.checked })}
                />
                <label htmlFor="available" className="text-sm text-slate-700 dark:text-slate-300 font-medium">
                  Available for assignment
                </label>
              </div>

              <div className="pt-4 flex gap-3">
                <button
                  type="button"
                  onClick={() => setShowAddModal(false)}
                  className="flex-1 px-4 py-2 border border-slate-200 dark:border-slate-600 text-slate-600 dark:text-slate-300 font-bold rounded-lg hover:bg-slate-50 dark:hover:bg-slate-800"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="flex-1 px-4 py-2 bg-ocp-green hover:bg-green-700 text-white font-bold rounded-lg shadow-sm"
                >
                  Save Technician
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
      {/* Confirmation Modal */}
      {showDeleteModal && (
        <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-[80] p-4 animate-fade-in">
          <div className="bg-white dark:bg-ocp-cardDark rounded-xl shadow-xl w-full max-w-sm overflow-hidden border border-slate-200 dark:border-slate-700">
            <div className="p-6 text-center">
              <div className="w-12 h-12 bg-red-100 dark:bg-red-900/30 rounded-full flex items-center justify-center mx-auto mb-4 text-red-600 dark:text-red-400">
                <Trash2 size={24} />
              </div>
              <h3 className="text-lg font-bold text-slate-900 dark:text-white mb-2">Confirm Deletion</h3>
              <p className="text-slate-500 dark:text-slate-400 text-sm mb-6">
                Are you sure you want to delete {isBulkDelete ? `${selectedIds.size} technicians` : 'this technician'}? This action cannot be undone.
              </p>
              <div className="flex gap-3 justify-center">
                <button
                  onClick={() => setShowDeleteModal(false)}
                  className="px-4 py-2 border border-slate-200 dark:border-slate-600 text-slate-600 dark:text-slate-300 font-bold rounded-lg hover:bg-slate-50 dark:hover:bg-slate-800 transition-colors"
                >
                  Cancel
                </button>
                <button
                  onClick={confirmDelete}
                  className="px-4 py-2 bg-red-600 hover:bg-red-700 text-white font-bold rounded-lg shadow-sm transition-colors"
                >
                  Delete
                </button>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Edit Technician Modal */}
      {showEditModal && editingTech && (
        <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-[80] p-4 animate-fade-in">
          <div className="bg-white dark:bg-ocp-cardDark rounded-xl shadow-xl w-full max-w-md overflow-hidden">
            <div className="px-6 py-4 border-b border-slate-100 dark:border-slate-700 flex justify-between items-center">
              <h3 className="text-lg font-bold text-slate-900 dark:text-white">Edit Technician</h3>
              <button onClick={() => setShowEditModal(false)} className="text-slate-400 hover:text-slate-600">
                &times;
              </button>
            </div>
            <form onSubmit={handleEditSubmit} className="p-6 space-y-4">
              <div>
                <label className="block text-xs font-bold text-slate-500 mb-1">Full Name</label>
                <input
                  type="text"
                  required
                  className="w-full px-3 py-2 bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-600 rounded-lg text-sm"
                  value={editingTech.name}
                  onChange={e => setEditingTech({ ...editingTech, name: e.target.value })}
                />
              </div>

              <div>
                <label className="block text-xs font-bold text-slate-500 mb-1">Role / Specialization</label>
                <select
                  className="w-full px-3 py-2 bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-600 rounded-lg text-sm"
                  value={['MECANIQUE', 'ELECTRIQUE', 'HYDRAULIQUE', 'AUTOMATISME', 'SUPERVISEUR'].includes(editingTech.role) ? editingTech.role : 'OTHER'}
                  onChange={e => setEditingTech({ ...editingTech, role: e.target.value })}
                >
                  <option value="MECANIQUE">MECANIQUE</option>
                  <option value="ELECTRIQUE">ELECTRIQUE</option>
                  <option value="HYDRAULIQUE">HYDRAULIQUE</option>
                  <option value="AUTOMATISME">AUTOMATISME</option>
                  <option value="SUPERVISEUR">SUPERVISEUR</option>
                  <option value="OTHER">Other (Specify)</option>
                </select>
                {(!['MECANIQUE', 'ELECTRIQUE', 'HYDRAULIQUE', 'AUTOMATISME', 'SUPERVISEUR'].includes(editingTech.role) || editingTech.role === 'OTHER') && (
                  <input
                    type="text"
                    placeholder="Enter custom role"
                    className="w-full mt-2 px-3 py-2 bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-600 rounded-lg text-sm"
                    value={editCustomRole}
                    onChange={e => setEditCustomRole(e.target.value)}
                  />
                )}
              </div>

              <div>
                <label className="block text-xs font-bold text-slate-500 mb-1">Phone Number</label>
                <input
                  type="text"
                  required
                  className="w-full px-3 py-2 bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-600 rounded-lg text-sm"
                  value={editingTech.phone}
                  onChange={e => setEditingTech({ ...editingTech, phone: e.target.value })}
                />
              </div>

              <div className="flex items-center gap-2">
                <input
                  type="checkbox"
                  id="edit-available"
                  className="w-4 h-4 text-ocp-green rounded border-slate-300 focus:ring-ocp-green"
                  checked={editingTech.available}
                  onChange={e => setEditingTech({ ...editingTech, available: e.target.checked })}
                />
                <label htmlFor="edit-available" className="text-sm text-slate-700 dark:text-slate-300 font-medium">
                  Available for assignment
                </label>
              </div>

              <div className="pt-4 flex gap-3">
                <button
                  type="button"
                  onClick={() => setShowEditModal(false)}
                  className="flex-1 px-4 py-2 border border-slate-200 dark:border-slate-600 text-slate-600 dark:text-slate-300 font-bold rounded-lg hover:bg-slate-50 dark:hover:bg-slate-800"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="flex-1 px-4 py-2 bg-ocp-green hover:bg-green-700 text-white font-bold rounded-lg shadow-sm"
                >
                  Save Changes
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
      {/* Success Modal */}
      {showSuccessModal && (
        <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-[80] p-4 animate-fade-in">
          <div className="bg-white dark:bg-ocp-cardDark rounded-xl shadow-xl w-full max-w-sm overflow-hidden text-center p-6">
            <div className="w-16 h-16 bg-green-100 dark:bg-green-900/30 rounded-full flex items-center justify-center mx-auto mb-4 text-green-600 dark:text-green-400">
              <CheckCircle size={32} />
            </div>
            <h3 className="text-xl font-bold text-slate-900 dark:text-white mb-2">Success!</h3>
            <p className="text-slate-500 dark:text-slate-400 mb-6">
              {successMessage}
            </p>
            <button
              onClick={() => setShowSuccessModal(false)}
              className="w-full px-4 py-2 bg-ocp-green hover:bg-green-700 text-white font-bold rounded-lg shadow-sm transition-colors"
            >
              Continue
            </button>
          </div>
        </div>
      )}

      {/* Example Format Modal */}
      {showExampleModal && (
        <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-[80] p-4 animate-fade-in" onClick={() => setShowExampleModal(false)}>
          <div className="bg-white dark:bg-ocp-cardDark rounded-xl shadow-xl w-full max-w-md overflow-hidden" onClick={e => e.stopPropagation()}>
            <div className="px-6 py-4 border-b border-slate-100 dark:border-slate-700 flex justify-between items-center">
              <h3 className="text-lg font-bold text-slate-900 dark:text-white">Excel Format Example</h3>
              <button onClick={() => setShowExampleModal(false)} className="text-slate-400 hover:text-slate-600">
                &times;
              </button>
            </div>
            <div className="p-6">
              <p className="text-sm text-slate-600 dark:text-slate-400 mb-4">
                Your Excel file should match the format below. No header row is required, but if present, it will be skipped if it contains "Name".
              </p>
              <div className="border border-slate-200 dark:border-slate-700 rounded-lg overflow-hidden shadow-sm">
                <img src={excelExampleImg} alt="Excel Format Example" className="w-full h-auto" />
              </div>
              <div className="mt-4 text-xs text-slate-500">
                <p><strong>Columns:</strong> Name, Role, Phone Number</p>
              </div>
            </div>
            <div className="px-6 py-4 bg-slate-50 dark:bg-slate-800/50 flex justify-end">
              <button
                onClick={() => setShowExampleModal(false)}
                className="px-4 py-2 bg-ocp-green hover:bg-green-700 text-white font-bold rounded-lg shadow-sm"
              >
                Close
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Toast Notification */}
      {toast && (
        <Toast
          message={toast.message}
          type={toast.type}
          onClose={() => setToast(null)}
        />
      )}
      {/* Details Modal */}
      {showDetailsModal && selectedTech && (
        <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-[80] p-4 animate-fade-in" onClick={() => setShowDetailsModal(false)}>
          <div className="bg-white dark:bg-ocp-cardDark rounded-xl shadow-xl w-full max-w-md overflow-hidden" onClick={e => e.stopPropagation()}>
            <div className="px-6 py-4 border-b border-slate-100 dark:border-slate-700 flex justify-between items-center">
              <h3 className="text-lg font-bold text-slate-900 dark:text-white">Technician Details</h3>
              <button onClick={() => setShowDetailsModal(false)} className="text-slate-400 hover:text-slate-600 p-2 -mr-2 text-2xl leading-none">
                &times;
              </button>
            </div>
            <div className="p-6 space-y-6">
              <div className="flex items-center gap-4">
                <div className="w-16 h-16 rounded-full bg-slate-200 dark:bg-slate-700 flex items-center justify-center text-xl font-bold text-slate-600 dark:text-slate-300">
                  {selectedTech.name.charAt(0)}
                </div>
                <div>
                  <h2 className="text-xl font-bold text-slate-900 dark:text-white">{selectedTech.name}</h2>
                  <span className="inline-flex items-center gap-1 px-2.5 py-0.5 bg-slate-100 dark:bg-slate-800 text-slate-700 dark:text-slate-300 rounded-md text-xs font-bold border border-slate-200 dark:border-slate-700 mt-1">
                    <BadgeCheck size={12} className="text-ocp-green" /> {selectedTech.role}
                  </span>
                </div>
              </div>

              <div className="grid grid-cols-2 gap-4">
                <div className="p-3 bg-slate-50 dark:bg-slate-800/50 rounded-lg border border-slate-100 dark:border-slate-700">
                  <p className="text-xs text-slate-500 uppercase font-bold mb-1">Phone</p>
                  <p className="text-slate-900 dark:text-white font-mono flex items-center gap-2">
                    <Phone size={14} className="text-slate-400" /> {selectedTech.phone}
                  </p>
                </div>
                <div className="p-3 bg-slate-50 dark:bg-slate-800/50 rounded-lg border border-slate-100 dark:border-slate-700">
                  <p className="text-xs text-slate-500 uppercase font-bold mb-1">Status</p>
                  <div className="flex items-center">
                    {selectedTech.available ? (
                      <span className="text-green-600 dark:text-green-400 font-bold flex items-center gap-1">
                        <CheckCircle size={14} /> Available
                      </span>
                    ) : (
                      <span className="text-slate-500 dark:text-slate-400 font-bold flex items-center gap-1">
                        <XCircle size={14} /> Unavailable
                      </span>
                    )}
                  </div>
                </div>
              </div>

              <div className="flex flex-col gap-3 pt-2">
                <div className="flex gap-3">
                  <button
                    onClick={() => {
                      setShowDetailsModal(false);
                      handleEdit(selectedTech.id);
                    }}
                    className="flex-1 px-4 py-2 bg-blue-50 dark:bg-blue-900/20 text-blue-600 dark:text-blue-400 font-bold rounded-lg hover:bg-blue-100 dark:hover:bg-blue-900/30 transition-colors flex items-center justify-center gap-2"
                  >
                    <Edit size={18} /> Modify
                  </button>
                  <button
                    onClick={() => {
                      setShowDetailsModal(false);
                      handleDelete(selectedTech.id);
                    }}
                    className="flex-1 px-4 py-2 bg-red-50 dark:bg-red-900/20 text-red-600 dark:text-red-400 font-bold rounded-lg hover:bg-red-100 dark:hover:bg-red-900/30 transition-colors flex items-center justify-center gap-2"
                  >
                    <Trash2 size={18} /> Delete
                  </button>
                </div>
                <button
                  onClick={() => setShowDetailsModal(false)}
                  className="w-full px-4 py-2 border border-slate-200 dark:border-slate-600 text-slate-600 dark:text-slate-300 font-bold rounded-lg hover:bg-slate-50 dark:hover:bg-slate-800 transition-colors"
                >
                  Close
                </button>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

export default HumanResources;
