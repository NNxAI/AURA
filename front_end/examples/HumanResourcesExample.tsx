// Example: HumanResources with Real API Integration

import React, { useState, useEffect } from 'react';
import api, { Technician } from '../utils/api';
import { Users, Loader2, Plus, Edit, Trash2 } from 'lucide-react';

const HumanResourcesExample = () => {
  const [technicians, setTechnicians] = useState<Technician[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [showAddForm, setShowAddForm] = useState(false);

  // Form state for adding new technician
  const [formData, setFormData] = useState({
    first_name: '',
    last_name: '',
    specialization: 'MECANIQUE' as const,
    phone_number: '',
    email: '',
  });

  // Load technicians on mount
  useEffect(() => {
    loadTechnicians();
  }, []);

  const loadTechnicians = async () => {
    setLoading(true);
    setError(null);
    
    try {
      const data = await api.getTechnicians();
      setTechnicians(data);
      console.log('Loaded technicians:', data);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load technicians');
      console.error('Load error:', err);
    } finally {
      setLoading(false);
    }
  };

  const handleAddTechnician = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError(null);

    try {
      const newTech = await api.createTechnician(formData);
      setTechnicians([...technicians, newTech]);
      
      // Reset form
      setFormData({
        first_name: '',
        last_name: '',
        specialization: 'MECANIQUE',
        phone_number: '',
        email: '',
      });
      setShowAddForm(false);
      
      console.log('Created technician:', newTech);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to create technician');
      console.error('Create error:', err);
    } finally {
      setLoading(false);
    }
  };

  const handleDeleteTechnician = async (id: number) => {
    if (!window.confirm('Are you sure you want to delete this technician?')) {
      return;
    }

    try {
      await api.deleteTechnician(id);
      setTechnicians(technicians.filter(t => t.id !== id));
      console.log('Deleted technician:', id);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to delete technician');
      console.error('Delete error:', err);
    }
  };

  const handleToggleAvailability = async (tech: Technician) => {
    try {
      const updated = await api.updateTechnician(tech.id!, {
        available: !tech.available,
      });
      
      setTechnicians(technicians.map(t => 
        t.id === tech.id ? updated : t
      ));
      
      console.log('Updated availability:', updated);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to update technician');
      console.error('Update error:', err);
    }
  };

  return (
    <div className="max-w-6xl mx-auto p-6 space-y-6">
      <div className="flex justify-between items-center">
        <div>
          <h1 className="text-2xl font-bold flex items-center gap-2">
            <Users /> Human Resources (API Example)
          </h1>
          <p className="text-gray-600 mt-1">Manage maintenance team members</p>
        </div>
        <button
          onClick={() => setShowAddForm(!showAddForm)}
          className="flex items-center gap-2 px-4 py-2 bg-green-600 text-white rounded hover:bg-green-700"
        >
          <Plus size={18} />
          Add Technician
        </button>
      </div>

      {/* Error Display */}
      {error && (
        <div className="bg-red-50 border border-red-200 rounded-lg p-4">
          <p className="text-red-800">{error}</p>
        </div>
      )}

      {/* Add Technician Form */}
      {showAddForm && (
        <div className="bg-white dark:bg-gray-800 rounded-lg shadow p-6">
          <h2 className="text-lg font-semibold mb-4">Add New Technician</h2>
          <form onSubmit={handleAddTechnician} className="space-y-4">
            <div className="grid grid-cols-2 gap-4">
              <div>
                <label className="block text-sm font-medium mb-1">First Name</label>
                <input
                  type="text"
                  required
                  value={formData.first_name}
                  onChange={(e) => setFormData({...formData, first_name: e.target.value})}
                  className="w-full px-3 py-2 border rounded"
                />
              </div>
              <div>
                <label className="block text-sm font-medium mb-1">Last Name</label>
                <input
                  type="text"
                  required
                  value={formData.last_name}
                  onChange={(e) => setFormData({...formData, last_name: e.target.value})}
                  className="w-full px-3 py-2 border rounded"
                />
              </div>
              <div>
                <label className="block text-sm font-medium mb-1">Specialization</label>
                <select
                  value={formData.specialization}
                  onChange={(e) => setFormData({...formData, specialization: e.target.value as any})}
                  className="w-full px-3 py-2 border rounded"
                >
                  <option value="MECANIQUE">Mechanical</option>
                  <option value="ELECTRIQUE">Electrical</option>
                  <option value="HYDRAULIQUE">Hydraulic</option>
                  <option value="AUTOMATISME">Automation</option>
                  <option value="SUPERVISEUR">Supervisor</option>
                </select>
              </div>
              <div>
                <label className="block text-sm font-medium mb-1">Phone Number</label>
                <input
                  type="tel"
                  required
                  value={formData.phone_number}
                  onChange={(e) => setFormData({...formData, phone_number: e.target.value})}
                  className="w-full px-3 py-2 border rounded"
                  placeholder="+212 600-123456"
                />
              </div>
              <div className="col-span-2">
                <label className="block text-sm font-medium mb-1">Email (optional)</label>
                <input
                  type="email"
                  value={formData.email}
                  onChange={(e) => setFormData({...formData, email: e.target.value})}
                  className="w-full px-3 py-2 border rounded"
                />
              </div>
            </div>
            <div className="flex gap-2">
              <button
                type="submit"
                disabled={loading}
                className="px-4 py-2 bg-blue-600 text-white rounded hover:bg-blue-700 disabled:opacity-50"
              >
                {loading ? 'Creating...' : 'Create Technician'}
              </button>
              <button
                type="button"
                onClick={() => setShowAddForm(false)}
                className="px-4 py-2 bg-gray-300 text-gray-800 rounded hover:bg-gray-400"
              >
                Cancel
              </button>
            </div>
          </form>
        </div>
      )}

      {/* Technicians List */}
      <div className="bg-white dark:bg-gray-800 rounded-lg shadow overflow-hidden">
        <div className="px-6 py-4 border-b">
          <h2 className="font-semibold">Team Members ({technicians.length})</h2>
        </div>

        {loading && technicians.length === 0 ? (
          <div className="p-8 text-center">
            <Loader2 className="animate-spin mx-auto mb-2" size={32} />
            <p className="text-gray-600">Loading technicians...</p>
          </div>
        ) : technicians.length === 0 ? (
          <div className="p-8 text-center text-gray-600">
            No technicians found. Add one to get started.
          </div>
        ) : (
          <table className="w-full">
            <thead className="bg-gray-50 dark:bg-gray-700">
              <tr>
                <th className="px-6 py-3 text-left text-sm font-medium">Name</th>
                <th className="px-6 py-3 text-left text-sm font-medium">Specialization</th>
                <th className="px-6 py-3 text-left text-sm font-medium">Phone</th>
                <th className="px-6 py-3 text-left text-sm font-medium">Status</th>
                <th className="px-6 py-3 text-right text-sm font-medium">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y">
              {technicians.map((tech) => (
                <tr key={tech.id} className="hover:bg-gray-50 dark:hover:bg-gray-700">
                  <td className="px-6 py-4">
                    <div className="font-medium">
                      {tech.first_name} {tech.last_name}
                    </div>
                    {tech.email && (
                      <div className="text-sm text-gray-500">{tech.email}</div>
                    )}
                  </td>
                  <td className="px-6 py-4">
                    <span className="px-2 py-1 bg-blue-100 text-blue-800 rounded text-sm">
                      {tech.specialization}
                    </span>
                  </td>
                  <td className="px-6 py-4 font-mono text-sm">{tech.phone_number}</td>
                  <td className="px-6 py-4">
                    <button
                      onClick={() => handleToggleAvailability(tech)}
                      className={`px-2 py-1 rounded text-sm ${
                        tech.available
                          ? 'bg-green-100 text-green-800'
                          : 'bg-gray-100 text-gray-800'
                      }`}
                    >
                      {tech.available ? 'Available' : 'Unavailable'}
                    </button>
                  </td>
                  <td className="px-6 py-4 text-right">
                    <button
                      onClick={() => handleDeleteTechnician(tech.id!)}
                      className="p-2 text-red-600 hover:bg-red-50 rounded"
                      title="Delete"
                    >
                      <Trash2 size={16} />
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  );
};

export default HumanResourcesExample;

/*
 * USAGE INSTRUCTIONS:
 * 
 * This example shows a complete CRUD implementation with the API:
 * - CREATE: Add new technicians
 * - READ: Load and display technicians
 * - UPDATE: Toggle availability status
 * - DELETE: Remove technicians
 * 
 * Key patterns demonstrated:
 * 1. Loading states for all operations
 * 2. Error handling and display
 * 3. Optimistic UI updates
 * 4. Form validation
 * 5. Confirmation dialogs for destructive actions
 * 
 * To use in your project:
 * 1. Copy relevant parts to your actual HumanResources.tsx
 * 2. Adapt the styling to match your design system
 * 3. Add additional features as needed (edit, search, filter)
 */
