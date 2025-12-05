import React, { useState, useEffect } from 'react';
import { 
  Plus, 
  Edit, 
  Trash2, 
  X, 
  Search, 
  AlertCircle, 
  Upload,
  Database,
  FileSpreadsheet
} from 'lucide-react';
import Toast from '../components/Toast';

interface BreakdownEvent {
  id: string;
  failure_type: string;
  description: string;
  start_time: string;
  end_time: string;
  source: 'historical' | 'manual' | 'auto';
  integrated_in_training: boolean;
  confidence_score: number;
}

const BreakdownHistory = () => {
  const [breakdowns, setBreakdowns] = useState<BreakdownEvent[]>([]);
  const [filteredBreakdowns, setFilteredBreakdowns] = useState<BreakdownEvent[]>([]);
  const [loading, setLoading] = useState(true);
  const [searchQuery, setSearchQuery] = useState('');
  const [showSearch, setShowSearch] = useState(false);
  const [openDropdownId, setOpenDropdownId] = useState<string | null>(null);
  
  // Modal states
  const [showAddModal, setShowAddModal] = useState(false);
  const [showEditModal, setShowEditModal] = useState(false);
  const [showDeleteModal, setShowDeleteModal] = useState(false);
  const [editingBreakdown, setEditingBreakdown] = useState<BreakdownEvent | null>(null);
  const [deletingId, setDeletingId] = useState<string | null>(null);
  
  // Form states
  const [formData, setFormData] = useState({
    failure_type: '',
    description: '',
    start_time: '',
    end_time: ''
  });
  
  const [uploadedFile, setUploadedFile] = useState<File | null>(null);
  const [toast, setToast] = useState<{ message: string; type: 'success' | 'error' } | null>(null);

  // Close dropdown when clicking outside
  useEffect(() => {
    const handleClickOutside = (event: MouseEvent) => {
      if (openDropdownId && !(event.target as Element).closest('.dropdown-container')) {
        setOpenDropdownId(null);
      }
    };
    document.addEventListener('click', handleClickOutside);
    return () => document.removeEventListener('click', handleClickOutside);
  }, [openDropdownId]);

  // Fetch breakdowns from API
  useEffect(() => {
    fetchBreakdowns();
  }, []);

  // Apply search filter
  useEffect(() => {
    if (searchQuery.trim()) {
      const filtered = breakdowns.filter(breakdown =>
        breakdown.failure_type.toLowerCase().includes(searchQuery.toLowerCase()) ||
        breakdown.description.toLowerCase().includes(searchQuery.toLowerCase())
      );
      setFilteredBreakdowns(filtered);
    } else {
      setFilteredBreakdowns(breakdowns);
    }
  }, [searchQuery, breakdowns]);

  const fetchBreakdowns = async () => {
    try {
      const response = await fetch('http://localhost:8000/api/all-failures/');
      if (!response.ok) throw new Error('Failed to fetch');
      const data = await response.json();
      setBreakdowns(data.results || []);
      setFilteredBreakdowns(data.results || []);
    } catch (error) {
      console.error('Error fetching breakdowns:', error);
      setToast({ message: 'Erreur lors du chargement des données', type: 'error' });
    } finally {
      setLoading(false);
    }
  };

  const getTypeBadgeColor = (type: string) => {
    switch (type) {
      case 'MM':
        return 'bg-red-100 text-red-700 dark:bg-red-900/30 dark:text-red-400 border-red-200 dark:border-red-700';
      case 'MP':
        return 'bg-orange-100 text-orange-700 dark:bg-orange-900/30 dark:text-orange-400 border-orange-200 dark:border-orange-700';
      case 'ME':
        return 'bg-blue-100 text-blue-700 dark:bg-blue-900/30 dark:text-blue-400 border-blue-200 dark:border-blue-700';
      case 'MI':
        return 'bg-purple-100 text-purple-700 dark:bg-purple-900/30 dark:text-purple-400 border-purple-200 dark:border-purple-700';
      default:
        return 'bg-slate-100 text-slate-700 dark:bg-slate-800 dark:text-slate-300 border-slate-200 dark:border-slate-700';
    }
  };

  const getSourceBadge = (source: string) => {
    if (source === 'historical') {
      return (
        <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded text-xs font-medium bg-amber-100 text-amber-700 dark:bg-amber-900/30 dark:text-amber-400">
          <FileSpreadsheet size={12} />
          Excel
        </span>
      );
    }
    return (
      <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded text-xs font-medium bg-green-100 text-green-700 dark:bg-green-900/30 dark:text-green-400">
        <Database size={12} />
        Manuel
      </span>
    );
  };

  // Check if breakdown can be edited (only manual ones)
  const canEditBreakdown = (breakdown: BreakdownEvent) => {
    return breakdown.source !== 'historical';
  };

  const handleAdd = () => {
    setFormData({ failure_type: '', description: '', start_time: '', end_time: '' });
    setUploadedFile(null);
    setShowAddModal(true);
  };

  const handleFileUpload = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (file) {
      const validTypes = ['application/vnd.ms-excel', 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet', 'text/csv'];
      if (validTypes.includes(file.type) || file.name.endsWith('.xlsx') || file.name.endsWith('.xls') || file.name.endsWith('.csv')) {
        setUploadedFile(file);
        setToast({ message: `Fichier "${file.name}" uploadé`, type: 'success' });
      } else {
        setToast({ message: 'Format non supporté. Utilisez Excel (.xlsx, .xls) ou CSV', type: 'error' });
      }
    }
  };

  const handleEdit = (breakdown: BreakdownEvent) => {
    setEditingBreakdown(breakdown);
    setFormData({
      failure_type: breakdown.failure_type,
      description: breakdown.description || '',
      start_time: formatDateForInput(breakdown.start_time),
      end_time: breakdown.end_time ? formatDateForInput(breakdown.end_time) : ''
    });
    setShowEditModal(true);
  };

  const handleDelete = (id: string) => {
    setDeletingId(id);
    setShowDeleteModal(true);
  };

  const formatDateForInput = (dateString: string) => {
    if (!dateString) return '';
    const date = new Date(dateString);
    const year = date.getFullYear();
    const month = String(date.getMonth() + 1).padStart(2, '0');
    const day = String(date.getDate()).padStart(2, '0');
    const hours = String(date.getHours()).padStart(2, '0');
    const minutes = String(date.getMinutes()).padStart(2, '0');
    return `${year}-${month}-${day}T${hours}:${minutes}`;
  };

  const formatDateForDisplay = (dateString: string) => {
    if (!dateString) return '-';
    const date = new Date(dateString);
    return date.toLocaleString('fr-FR', {
      year: 'numeric',
      month: '2-digit',
      day: '2-digit',
      hour: '2-digit',
      minute: '2-digit'
    });
  };

  const submitAdd = async () => {
    if (!formData.failure_type.trim() || !formData.start_time) {
      setToast({ message: 'Veuillez remplir les champs obligatoires', type: 'error' });
      return;
    }

    try {
      const response = await fetch('http://localhost:8000/api/failures/', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          failure_type: formData.failure_type,
          description: formData.description,
          start_time: formData.start_time,
          end_time: formData.end_time || null
        })
      });

      if (!response.ok) throw new Error('Failed to create');
      
      setToast({ message: 'Panne ajoutée avec succès', type: 'success' });
      setShowAddModal(false);
      fetchBreakdowns();
    } catch (error) {
      console.error('Error creating breakdown:', error);
      setToast({ message: 'Erreur lors de l\'ajout', type: 'error' });
    }
  };

  const submitEdit = async () => {
    if (!editingBreakdown || !formData.failure_type.trim() || !formData.start_time) {
      setToast({ message: 'Veuillez remplir les champs obligatoires', type: 'error' });
      return;
    }

    // Extract the real ID from the prefixed format (e.g., "new_123" -> "123")
    const realId = editingBreakdown.id.replace(/^(new_|hist_)/, '');

    try {
      const response = await fetch(`http://localhost:8000/api/failures/${realId}/`, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          failure_type: formData.failure_type,
          description: formData.description,
          start_time: formData.start_time,
          end_time: formData.end_time || null
        })
      });

      if (!response.ok) throw new Error('Failed to update');
      
      setToast({ message: 'Panne modifiée avec succès', type: 'success' });
      setShowEditModal(false);
      setEditingBreakdown(null);
      fetchBreakdowns();
    } catch (error) {
      console.error('Error updating breakdown:', error);
      setToast({ message: 'Erreur lors de la modification', type: 'error' });
    }
  };

  const confirmDelete = async () => {
    if (!deletingId) return;

    // Extract the real ID from the prefixed format (e.g., "new_123" -> "123")
    const realId = deletingId.replace(/^(new_|hist_)/, '');

    try {
      const response = await fetch(`http://localhost:8000/api/failures/${realId}/`, {
        method: 'DELETE'
      });

      if (!response.ok) throw new Error('Failed to delete');
      
      setToast({ message: 'Panne supprimée avec succès', type: 'success' });
      setShowDeleteModal(false);
      setDeletingId(null);
      fetchBreakdowns();
    } catch (error) {
      console.error('Error deleting breakdown:', error);
      setToast({ message: 'Erreur lors de la suppression', type: 'error' });
    }
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center h-96">
        <div className="text-center">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-ocp-green mx-auto mb-4"></div>
          <p className="text-slate-600 dark:text-slate-400">Chargement...</p>
        </div>
      </div>
    );
  }

  return (
    <div className="max-w-6xl mx-auto space-y-8 animate-fade-in pb-10">

      {/* Header */}
      <div className="mb-6">
        <div className="flex items-center justify-between mb-4">
          <div>
            <h1 className="text-2xl font-semibold text-slate-900 dark:text-white">Historique de Panne</h1>
            <p className="text-sm text-slate-500 dark:text-slate-400 mt-0.5">
              {filteredBreakdowns.length} {filteredBreakdowns.length === 1 ? 'panne enregistrée' : 'pannes enregistrées'}
            </p>
          </div>
          
          <div className="flex items-center gap-2">
            {showSearch ? (
              <div className="relative">
                <Search className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400" size={18} />
                <input
                  type="text"
                  placeholder="Rechercher..."
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  onBlur={() => !searchQuery && setShowSearch(false)}
                  className="w-64 pl-10 pr-4 py-2 rounded-lg border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 text-sm text-slate-900 dark:text-white placeholder-slate-400 focus:outline-none focus:ring-2 focus:ring-ocp-green/20 focus:border-ocp-green transition-all"
                  autoFocus
                />
              </div>
            ) : (
              <button
                onClick={() => setShowSearch(true)}
                className="flex items-center gap-2 bg-white dark:bg-slate-800 hover:bg-slate-50 dark:hover:bg-slate-700 text-slate-700 dark:text-slate-300 px-4 py-2 rounded-lg font-medium transition-colors text-sm border border-slate-200 dark:border-slate-700"
              >
                <Search size={18} />
                <span className="hidden sm:inline">Rechercher</span>
              </button>
            )}
            
            <button
              onClick={handleAdd}
              className="flex items-center gap-2 bg-ocp-green hover:bg-green-700 text-white px-4 py-2 rounded-lg font-medium transition-colors text-sm"
            >
              <Plus size={18} />
              <span className="hidden sm:inline">Nouvelle Panne</span>
            </button>
          </div>
        </div>
      </div>

      {/* Table */}
      <div className="overflow-x-auto bg-white dark:bg-slate-800 rounded-xl border border-slate-200 dark:border-slate-700 shadow-sm">
          <table className="w-full">
              <thead>
                <tr className="bg-gradient-to-r from-slate-50 to-slate-100/50 dark:from-slate-800 dark:to-slate-700/50 border-b border-slate-200 dark:border-slate-700">
                  <th className="px-6 py-3.5 text-left text-xs font-semibold text-slate-700 dark:text-slate-300 uppercase tracking-wider">
                    Type
                  </th>
                  <th className="px-6 py-3.5 text-left text-xs font-semibold text-slate-700 dark:text-slate-300 uppercase tracking-wider">
                    Source
                  </th>
                  <th className="px-6 py-3.5 text-left text-xs font-semibold text-slate-700 dark:text-slate-300 uppercase tracking-wider">
                    Description
                  </th>
                  <th className="px-6 py-3.5 text-left text-xs font-semibold text-slate-700 dark:text-slate-300 uppercase tracking-wider">
                    Début
                  </th>
                  <th className="px-6 py-3.5 text-left text-xs font-semibold text-slate-700 dark:text-slate-300 uppercase tracking-wider">
                    Fin
                  </th>
                  <th className="px-6 py-3.5 text-right text-xs font-semibold text-slate-700 dark:text-slate-300 uppercase tracking-wider">
                    Actions
                  </th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-slate-700/50">
                {filteredBreakdowns.length === 0 ? (
                  <tr>
                    <td colSpan={6} className="px-6 py-16 text-center">
                      <div className="flex flex-col items-center">
                        <div className="w-16 h-16 bg-slate-100 dark:bg-slate-700 rounded-full flex items-center justify-center mb-4">
                          <AlertCircle size={32} className="text-slate-400 dark:text-slate-500" />
                        </div>
                        <p className="text-slate-600 dark:text-slate-400 font-medium text-base mb-1">
                          {searchQuery ? 'Aucun résultat trouvé' : 'Aucune panne enregistrée'}
                        </p>
                        <p className="text-slate-500 dark:text-slate-500 text-sm">
                          {searchQuery ? 'Essayez avec un autre terme de recherche' : 'Commencez par ajouter une nouvelle panne'}
                        </p>
                      </div>
                    </td>
                  </tr>
                ) : (
                  filteredBreakdowns.map((breakdown, index) => (
                    <tr 
                      key={breakdown.id}
                      className="hover:bg-slate-50 dark:hover:bg-slate-700/30 transition-all duration-150 group"
                    >
                      <td className="px-6 py-4 whitespace-nowrap">
                        <span 
                          className={`inline-flex items-center gap-1 px-2.5 py-1 rounded-md text-xs font-semibold border ${getTypeBadgeColor(breakdown.failure_type)}`}
                        >
                          {breakdown.failure_type}
                        </span>
                      </td>
                      <td className="px-6 py-4 whitespace-nowrap">
                        {getSourceBadge(breakdown.source)}
                      </td>
                      <td className="px-6 py-4">
                        <span className="text-sm font-medium text-slate-900 dark:text-white line-clamp-2">
                          {breakdown.description || '-'}
                        </span>
                      </td>
                      <td className="px-6 py-4 whitespace-nowrap">
                        <span className="text-sm text-slate-600 dark:text-slate-400 font-mono">
                          {formatDateForDisplay(breakdown.start_time)}
                        </span>
                      </td>
                      <td className="px-6 py-4 whitespace-nowrap">
                        <span className="text-sm text-slate-600 dark:text-slate-400 font-mono">
                          {formatDateForDisplay(breakdown.end_time)}
                        </span>
                      </td>
                      <td className="px-6 py-4">
                        {canEditBreakdown(breakdown) ? (
                          <div className="flex items-center justify-end gap-1 opacity-0 group-hover:opacity-100 transition-opacity">
                            <button
                              onClick={() => handleEdit(breakdown)}
                              className="p-2 hover:bg-blue-50 dark:hover:bg-blue-900/20 rounded-md text-slate-600 dark:text-slate-400 hover:text-blue-600 dark:hover:text-blue-400 transition-all"
                              title="Modifier"
                            >
                              <Edit size={16} />
                            </button>
                            <button
                              onClick={() => handleDelete(breakdown.id)}
                              className="p-2 hover:bg-red-50 dark:hover:bg-red-900/20 rounded-md text-slate-600 dark:text-slate-400 hover:text-red-600 dark:hover:text-red-400 transition-all"
                              title="Supprimer"
                            >
                              <Trash2 size={16} />
                            </button>
                          </div>
                        ) : (
                          <div className="flex items-center justify-end">
                            <span className="text-xs text-slate-400 dark:text-slate-500 italic">
                              Lecture seule
                            </span>
                          </div>
                        )}
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
      </div>

      {/* Add Modal */}
      {showAddModal && (
        <div className="fixed inset-0 bg-black/60 backdrop-blur-sm z-50 flex items-center justify-center p-4">
          <div className="bg-white dark:bg-slate-800 rounded-lg shadow-xl max-w-lg w-full">
            <div className="px-6 py-4 border-b border-slate-200 dark:border-slate-700 flex items-center justify-between">
              <h3 className="text-lg font-semibold text-slate-900 dark:text-white">
                Ajouter une Panne
              </h3>
              <button onClick={() => setShowAddModal(false)} className="p-1 hover:bg-slate-100 dark:hover:bg-slate-700 rounded transition-colors">
                <X size={18} className="text-slate-500" />
              </button>
            </div>
            
            <div className="p-6 space-y-4">
              <div>
                <label className="block text-sm font-medium text-slate-700 dark:text-slate-300 mb-1.5">
                  Type de Panne <span className="text-red-500">*</span>
                </label>
                <input
                  type="text"
                  value={formData.failure_type}
                  onChange={(e) => setFormData({ ...formData, failure_type: e.target.value })}
                  placeholder="ex: MM, MP, ME, MI"
                  className="w-full px-3 py-2 rounded-lg border border-slate-200 dark:border-slate-600 bg-white dark:bg-slate-700 text-slate-900 dark:text-white text-sm placeholder-slate-400 focus:outline-none focus:ring-2 focus:ring-ocp-green/20 focus:border-ocp-green transition-all"
                />
              </div>
              
              <div>
                <label className="block text-sm font-medium text-slate-700 dark:text-slate-300 mb-1.5">
                  Description
                </label>
                <textarea
                  value={formData.description}
                  onChange={(e) => setFormData({ ...formData, description: e.target.value })}
                  placeholder="Décrivez la panne..."
                  rows={3}
                  className="w-full px-3 py-2 rounded-lg border border-slate-200 dark:border-slate-600 bg-white dark:bg-slate-700 text-slate-900 dark:text-white text-sm placeholder-slate-400 focus:outline-none focus:ring-2 focus:ring-ocp-green/20 focus:border-ocp-green transition-all resize-none"
                />
              </div>
              
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="block text-sm font-medium text-slate-700 dark:text-slate-300 mb-1.5">
                    Début <span className="text-red-500">*</span>
                  </label>
                  <input
                    type="datetime-local"
                    value={formData.start_time}
                    onChange={(e) => setFormData({ ...formData, start_time: e.target.value })}
                    className="w-full px-3 py-2 rounded-lg border border-slate-200 dark:border-slate-600 bg-white dark:bg-slate-700 text-slate-900 dark:text-white text-sm focus:outline-none focus:ring-2 focus:ring-ocp-green/20 focus:border-ocp-green transition-all"
                  />
                </div>
                
                <div>
                  <label className="block text-sm font-medium text-slate-700 dark:text-slate-300 mb-1.5">
                    Fin
                  </label>
                  <input
                    type="datetime-local"
                    value={formData.end_time}
                    onChange={(e) => setFormData({ ...formData, end_time: e.target.value })}
                    className="w-full px-3 py-2 rounded-lg border border-slate-200 dark:border-slate-600 bg-white dark:bg-slate-700 text-slate-900 dark:text-white text-sm focus:outline-none focus:ring-2 focus:ring-ocp-green/20 focus:border-ocp-green transition-all"
                  />
                </div>
              </div>

              {/* File Upload Section */}
              <div>
                <label className="block text-sm font-medium text-slate-700 dark:text-slate-300 mb-1.5">
                  Document Excel/CSV (optionnel)
                </label>
                <div className="flex items-center gap-2">
                  <label className="flex-1 cursor-pointer">
                    <div className={`flex items-center justify-center gap-2 px-3 py-2 rounded-lg border text-sm transition-colors ${
                      uploadedFile 
                        ? 'border-green-500 bg-green-50 dark:bg-green-900/20 text-green-700 dark:text-green-400' 
                        : 'border-blue-500 bg-blue-50 dark:bg-blue-900/20 hover:bg-blue-100 dark:hover:bg-blue-900/30 text-blue-700 dark:text-blue-400'
                    }`}>
                      <Upload size={16} />
                      <span className="truncate">{uploadedFile ? uploadedFile.name : 'Choisir un fichier'}</span>
                    </div>
                    <input
                      type="file"
                      accept=".xlsx,.xls,.csv"
                      onChange={handleFileUpload}
                      className="hidden"
                    />
                  </label>
                  {uploadedFile && (
                    <button
                      onClick={() => setUploadedFile(null)}
                      className="p-2 hover:bg-red-50 dark:hover:bg-red-900/20 rounded text-red-600 dark:text-red-400 transition-colors"
                      title="Supprimer le fichier"
                    >
                      <X size={16} />
                    </button>
                  )}
                </div>
                <p className="text-xs text-slate-500 dark:text-slate-400 mt-1">
                  Formats acceptés: .xlsx, .xls, .csv
                </p>
              </div>
            </div>
            
            <div className="px-6 py-4 border-t border-slate-200 dark:border-slate-700 flex gap-3 justify-end">
              <button
                onClick={() => setShowAddModal(false)}
                className="px-4 py-2 rounded-lg text-slate-700 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-700 transition-colors text-sm font-medium"
              >
                Annuler
              </button>
              <button
                onClick={submitAdd}
                className="px-4 py-2 rounded-lg bg-ocp-green hover:bg-green-700 text-white transition-colors text-sm font-medium"
              >
                Ajouter
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Edit Modal */}
      {showEditModal && editingBreakdown && (
        <div className="fixed inset-0 bg-black/60 backdrop-blur-sm z-50 flex items-center justify-center p-4">
          <div className="bg-white dark:bg-slate-800 rounded-lg shadow-xl max-w-lg w-full">
            <div className="px-6 py-4 border-b border-slate-200 dark:border-slate-700 flex items-center justify-between">
              <h3 className="text-lg font-semibold text-slate-900 dark:text-white">
                Modifier la Panne
              </h3>
              <button onClick={() => setShowEditModal(false)} className="p-1 hover:bg-slate-100 dark:hover:bg-slate-700 rounded transition-colors">
                <X size={18} className="text-slate-500" />
              </button>
            </div>
            
            <div className="p-6 space-y-4">
              <div>
                <label className="block text-sm font-medium text-slate-700 dark:text-slate-300 mb-1.5">
                  Type de Panne <span className="text-red-500">*</span>
                </label>
                <input
                  type="text"
                  value={formData.failure_type}
                  onChange={(e) => setFormData({ ...formData, failure_type: e.target.value })}
                  placeholder="ex: MM, MP, ME, MI"
                  className="w-full px-3 py-2 rounded-lg border border-slate-200 dark:border-slate-600 bg-white dark:bg-slate-700 text-slate-900 dark:text-white text-sm placeholder-slate-400 focus:outline-none focus:ring-2 focus:ring-ocp-green/20 focus:border-ocp-green transition-all"
                />
              </div>
              
              <div>
                <label className="block text-sm font-medium text-slate-700 dark:text-slate-300 mb-1.5">
                  Description
                </label>
                <textarea
                  value={formData.description}
                  onChange={(e) => setFormData({ ...formData, description: e.target.value })}
                  placeholder="Décrivez la panne..."
                  rows={3}
                  className="w-full px-3 py-2 rounded-lg border border-slate-200 dark:border-slate-600 bg-white dark:bg-slate-700 text-slate-900 dark:text-white text-sm placeholder-slate-400 focus:outline-none focus:ring-2 focus:ring-ocp-green/20 focus:border-ocp-green transition-all resize-none"
                />
              </div>
              
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="block text-sm font-medium text-slate-700 dark:text-slate-300 mb-1.5">
                    Début <span className="text-red-500">*</span>
                  </label>
                  <input
                    type="datetime-local"
                    value={formData.start_time}
                    onChange={(e) => setFormData({ ...formData, start_time: e.target.value })}
                    className="w-full px-3 py-2 rounded-lg border border-slate-200 dark:border-slate-600 bg-white dark:bg-slate-700 text-slate-900 dark:text-white text-sm focus:outline-none focus:ring-2 focus:ring-ocp-green/20 focus:border-ocp-green transition-all"
                  />
                </div>
                
                <div>
                  <label className="block text-sm font-medium text-slate-700 dark:text-slate-300 mb-1.5">
                    Fin
                  </label>
                  <input
                    type="datetime-local"
                    value={formData.end_time}
                    onChange={(e) => setFormData({ ...formData, end_time: e.target.value })}
                    className="w-full px-3 py-2 rounded-lg border border-slate-200 dark:border-slate-600 bg-white dark:bg-slate-700 text-slate-900 dark:text-white text-sm focus:outline-none focus:ring-2 focus:ring-ocp-green/20 focus:border-ocp-green transition-all"
                  />
                </div>
              </div>
            </div>
            
            <div className="px-6 py-4 border-t border-slate-200 dark:border-slate-700 flex gap-3 justify-end">
              <button
                onClick={() => setShowEditModal(false)}
                className="px-4 py-2 rounded-lg text-slate-700 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-700 transition-colors text-sm font-medium"
              >
                Annuler
              </button>
              <button
                onClick={submitEdit}
                className="px-4 py-2 rounded-lg bg-ocp-green hover:bg-green-700 text-white transition-colors text-sm font-medium"
              >
                Enregistrer
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Delete Confirmation Modal */}
      {showDeleteModal && (
        <div className="fixed inset-0 bg-black/60 backdrop-blur-sm z-50 flex items-center justify-center p-4">
          <div className="bg-white dark:bg-slate-800 rounded-lg shadow-xl max-w-sm w-full">
            <div className="p-6">
              <div className="flex items-start gap-4 mb-4">
                <div className="w-10 h-10 rounded-full bg-red-100 dark:bg-red-900/30 flex items-center justify-center flex-shrink-0">
                  <AlertCircle size={20} className="text-red-600 dark:text-red-400" />
                </div>
                <div className="flex-1">
                  <h3 className="text-base font-semibold text-slate-900 dark:text-white">
                    Supprimer cette panne ?
                  </h3>
                  <p className="text-sm text-slate-600 dark:text-slate-400 mt-1">
                    Cette action est irréversible.
                  </p>
                </div>
              </div>
              
              <div className="flex gap-3 justify-end mt-6">
                <button
                  onClick={() => setShowDeleteModal(false)}
                  className="px-4 py-2 rounded-lg text-slate-700 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-700 transition-colors text-sm font-medium"
                >
                  Annuler
                </button>
                <button
                  onClick={confirmDelete}
                  className="px-4 py-2 rounded-lg bg-red-600 hover:bg-red-700 text-white transition-colors text-sm font-medium"
                >
                  Supprimer
                </button>
              </div>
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
    </div>
  );
};

export default BreakdownHistory;
