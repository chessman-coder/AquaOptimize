import { useMemo, useRef, useState } from "react";
import {
  Plus,
  Pencil,
  Trash2,
  Upload,
  Droplets,
  X,
  Save,
  FileSpreadsheet,
} from "lucide-react";
import type { FormEvent, ChangeEvent } from "react";
import type { WaterZone } from "../types/water";
import { useWater } from "../context/WaterContext";

type ZoneFormData = Omit<WaterZone, "id">;

const emptyForm: ZoneFormData = {
  zone: "",
  crop: "",
  demand: 0,
  priority: 1,
};

export default function DataInput() {
  const { waterInput, setWaterInput } = useWater();
  const [availableWater, setAvailableWater] = useState(
    waterInput.availableWater,
  );
  const [zones, setZones] = useState<WaterZone[]>(waterInput.zones);
  const [isFormOpen, setIsFormOpen] = useState(false);
  const [editingId, setEditingId] = useState<number | null>(null);
  const [formData, setFormData] = useState<ZoneFormData>(emptyForm);
  const [error, setError] = useState("");
  const [uploadMessage, setUploadMessage] = useState("");

  const fileInputRef = useRef<HTMLInputElement>(null);

  const updateZones = (nextZones: WaterZone[]) => {
    setZones(nextZones);
    setWaterInput({ availableWater, zones: nextZones });
  };

  const totalDemand = useMemo(
    () => zones.reduce((total, zone) => total + zone.demand, 0),
    [zones],
  );

  const openAddForm = () => {
    setEditingId(null);
    setFormData(emptyForm);
    setError("");
    setIsFormOpen(true);
  };

  const openEditForm = (zone: WaterZone) => {
    setEditingId(zone.id);
    setFormData({
      zone: zone.zone,
      crop: zone.crop,
      demand: zone.demand,
      priority: zone.priority,
    });
    setError("");
    setIsFormOpen(true);
  };

  const closeForm = () => {
    setIsFormOpen(false);
    setEditingId(null);
    setFormData(emptyForm);
    setError("");
  };

  const handleSubmit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setError("");

    if (!formData.zone.trim() || !formData.crop.trim()) {
      setError("Please enter both zone name and crop type.");
      return;
    }

    if (
      !Number.isFinite(formData.demand) ||
      formData.demand <= 0 ) {
      setError("Demand must be greater than zero.");
      return;
    }

    if (
      !Number.isInteger(formData.priority) ||
      formData.priority < 1 ||
      formData.priority > 5
    ) {
      setError("Priority must be a whole number between 1 and 5.");
      return;
    }

    const duplicateZone = zones.some(
      (zone) =>
        zone.zone.trim().toLowerCase() === formData.zone.trim().toLowerCase() &&
        zone.id !== editingId,
    );

    if (duplicateZone) {
      setError("This zone name already exists.");
      return;
    }

    if (editingId !== null) {
      updateZones(
        zones.map((zone) =>
          zone.id === editingId ? { ...formData, id: editingId } : zone,
        ),
      );
    } else {
      const newZone: WaterZone = {
        ...formData,
        id: Date.now(),
      };

      updateZones([...zones, newZone]);
    }

    closeForm();
  };

  const handleDelete = (id: number) => {
    updateZones(zones.filter((zone) => zone.id !== id));
  };

  const handleCSVUpload = async (event: ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0];

    if (!file) return;

    setUploadMessage("");

    try {
      const text = await file.text();
      const lines = text.trim().split(/\r?\n/);

      if (lines.length < 2) {
        throw new Error("The CSV file does not contain any data.");
      }

      const headers = lines[0]
        .split(",")
        .map((header) => header.trim().toLowerCase());

      const requiredHeaders = [
        "zone",
        "crop",
        "demand",
        "priority",
      ];

      const indexes = requiredHeaders.map((header) => headers.indexOf(header));

      if (indexes.some((index) => index === -1)) {
        throw new Error(
          "CSV must contain: zone, crop, demand, priority.",
        );
      }

      const importedZones: WaterZone[] = lines
        .slice(1)
        .filter((line) => line.trim())
        .map((line, index) => {
          const columns = line.split(",").map((value) => value.trim());

          const [zone, crop, demand, priority] = indexes.map(
            (columnIndex) => columns[columnIndex],
          );

          const parsedDemand = Number(demand);
          const parsedPriority = Number(priority);

          if (
            !zone ||
            !crop ||
            !Number.isFinite(parsedDemand) ||
            parsedDemand <= 0 ||
            !Number.isInteger(parsedPriority) ||
            parsedPriority < 1 ||
            parsedPriority > 5
          ) {
            throw new Error(`Invalid data on CSV row ${index + 2}.`);
          }

          return {
            id: Date.now() + index,
            zone,
            crop,
            demand: parsedDemand,
            priority: parsedPriority,
          };
        });

      if (importedZones.length === 0) {
        throw new Error("No valid zone records were found.");
      }

      const zoneNames = importedZones.map((zone) => zone.zone.toLowerCase());

      if (new Set(zoneNames).size !== zoneNames.length) {
        throw new Error("The CSV contains duplicate zone names.");
      }

      updateZones(importedZones);
      setUploadMessage(`Successfully imported ${importedZones.length} zones.`);
    } catch (error) {
      setUploadMessage(
        error instanceof Error ? error.message : "CSV upload failed.",
      );
    } finally {
      event.target.value = "";
    }
  };

  return (
    <div className="space-y-6">
      {/* Page Heading */}
      <div>
        <h1 className="text-2xl font-bold text-slate-800">
          Agricultural Data Input
        </h1>
        <p className="mt-1 text-sm text-slate-500">
          Manage water availability and agricultural zone requirements.
        </p>
      </div>

      {zones.length === 0 && (
        <div
          role="status"
          className="rounded-lg border border-amber-200 bg-amber-50 p-4 text-sm text-amber-800"
        >
          No data has been entered yet. Add an agricultural zone or upload a
          CSV file to get started.
        </div>
      )}

      {/* Water Availability */}
      <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
        <div className="flex items-center gap-3">
          <div className="rounded-lg bg-sky-50 p-3">
            <Droplets className="text-sky-600" size={22} />
          </div>
          <div>
            <h2 className="font-semibold text-slate-800">Water Availability</h2>
            <p className="text-sm text-slate-500">
              Total water supply for this allocation period
            </p>
          </div>
        </div>

        <div className="mt-5 max-w-sm">
          <label
            htmlFor="availableWater"
            className="mb-2 block text-sm font-medium text-slate-700"
          >
            Available Water (m³)
          </label>

          <input
            id="availableWater"
            type="number"
            min="0"
            value={availableWater}
            onChange={(event) =>
              (() => {
                const nextAvailableWater = Math.max(
                  0,
                  Number(event.target.value),
                );
                setAvailableWater(nextAvailableWater);
                setWaterInput({
                  availableWater: nextAvailableWater,
                  zones,
                });
              })()
            }
            className="w-full rounded-lg border border-slate-300 px-4 py-3 outline-none transition focus:border-cyan-600 focus:ring-2 focus:ring-cyan-100"
          />
        </div>
      </section>

      {/* Summary */}
      <section className="grid grid-cols-1 gap-4 sm:grid-cols-3">
        <div className="rounded-xl border border-slate-200 bg-white p-5">
          <p className="text-sm text-slate-500">Total Zones</p>
          <p className="mt-2 text-2xl font-bold text-slate-800">
            {zones.length}
          </p>
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-5">
          <p className="text-sm text-slate-500">Total Water Demand</p>
          <p className="mt-2 text-2xl font-bold text-slate-800">
            {totalDemand} m³
          </p>
        </div>
      </section>

      {/* Zone Table */}
      <section className="overflow-hidden rounded-xl border border-slate-200 bg-white shadow-sm">
        <div className="flex flex-col justify-between gap-4 border-b border-slate-100 p-5 sm:flex-row sm:items-center">
          <div>
            <h2 className="font-semibold text-slate-800">Agricultural Zones</h2>
            <p className="mt-1 text-sm text-slate-500">
              Manage crop demand and distribution priorities.
            </p>
          </div>

          <div className="flex flex-wrap gap-2">
            <input
              ref={fileInputRef}
              type="file"
              accept=".csv,text/csv"
              onChange={handleCSVUpload}
              className="hidden"
            />

            <button
              type="button"
              onClick={() => fileInputRef.current?.click()}
              className="flex items-center gap-2 rounded-lg border border-slate-300 px-4 py-2.5 text-sm font-medium text-slate-700 hover:bg-slate-50"
            >
              <Upload size={17} />
              Upload CSV
            </button>

            <button
              type="button"
              onClick={openAddForm}
              className="flex items-center gap-2 rounded-lg bg-cyan-700 px-4 py-2.5 text-sm font-medium text-white hover:bg-cyan-800"
            >
              <Plus size={18} />
              Add Zone
            </button>
          </div>
        </div>

        {uploadMessage && (
          <div className="border-b border-slate-100 px-5 py-3 text-sm text-slate-600">
            {uploadMessage}
          </div>
        )}

        <div className="overflow-x-auto">
          <table className="w-full min-w-175 text-left text-sm">
            <thead className="bg-slate-50 text-xs uppercase text-slate-500">
              <tr>
                <th className="px-5 py-4">Zone</th>
                <th className="px-5 py-4">Crop Type</th>
                <th className="px-5 py-4">Demand (m³)</th>
                <th className="px-5 py-4">Priority</th>
                <th className="px-5 py-4 text-right">Actions</th>
              </tr>
            </thead>

            <tbody className="divide-y divide-slate-100">
              {zones.map((zone) => (
                <tr key={zone.id} className="hover:bg-slate-50">
                  <td className="px-5 py-4 font-medium text-slate-800">
                    {zone.zone}
                  </td>
                  <td className="px-5 py-4 text-slate-600">{zone.crop}</td>
                  <td className="px-5 py-4 text-slate-600">{zone.demand}</td>
                  <td className="px-5 py-4">
                    <span className="rounded-full bg-amber-50 px-3 py-1 text-xs font-semibold text-amber-700">
                      {zone.priority}
                    </span>
                  </td>
                  <td className="px-5 py-4">
                    <div className="flex justify-end gap-2">
                      <button
                        type="button"
                        onClick={() => openEditForm(zone)}
                        aria-label={`Edit ${zone.zone}`}
                        className="rounded-lg p-2 text-sky-700 hover:bg-sky-50"
                      >
                        <Pencil size={17} />
                      </button>

                      <button
                        type="button"
                        onClick={() => handleDelete(zone.id)}
                        aria-label={`Delete ${zone.zone}`}
                        className="rounded-lg p-2 text-red-600 hover:bg-red-50"
                      >
                        <Trash2 size={17} />
                      </button>
                    </div>
                  </td>
                </tr>
              ))}

              {zones.length === 0 && (
                <tr>
                  <td
                    colSpan={6}
                    className="px-5 py-10 text-center text-slate-500"
                  >
                    No agricultural zones added yet.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </section>

      {/* Add / Edit Form */}
      {isFormOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center overflow-y-auto bg-black/40 p-4">
          <div className="my-auto w-full max-w-lg rounded-xl bg-white shadow-xl">
            <div className="flex items-center justify-between border-b border-slate-100 p-5">
              <div>
                <h2 className="font-semibold text-slate-800">
                  {editingId !== null ? "Edit Zone" : "Add Agricultural Zone"}
                </h2>
                <p className="mt-1 text-sm text-slate-500">
                  Enter the agricultural zone information.
                </p>
              </div>

              <button
                type="button"
                onClick={closeForm}
                aria-label="Close form"
                className="rounded-lg p-2 text-slate-500 hover:bg-slate-100"
              >
                <X size={20} />
              </button>
            </div>

            <form onSubmit={handleSubmit} className="space-y-4 p-5">
              <div>
                <label className="mb-1.5 block text-sm font-medium text-slate-700">
                  Zone Name
                </label>
                <input
                  required
                  value={formData.zone}
                  onChange={(event) =>
                    setFormData({
                      ...formData,
                      zone: event.target.value,
                    })
                  }
                  placeholder="e.g. Zone E"
                  className="w-full rounded-lg border border-slate-300 px-3 py-2.5 outline-none focus:border-cyan-600 focus:ring-2 focus:ring-cyan-100"
                />
              </div>

              <div>
                <label className="mb-1.5 block text-sm font-medium text-slate-700">
                  Crop Type
                </label>
                <input
                  required
                  value={formData.crop}
                  onChange={(event) =>
                    setFormData({
                      ...formData,
                      crop: event.target.value,
                    })
                  }
                  placeholder="e.g. Rice"
                  className="w-full rounded-lg border border-slate-300 px-3 py-2.5 outline-none focus:border-cyan-600 focus:ring-2 focus:ring-cyan-100"
                />
              </div>

              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="mb-1.5 block text-sm font-medium text-slate-700">
                    Demand (m³)
                  </label>
                  <input
                    required
                    type="number"
                    min="0.01"
                    step="any"
                    value={formData.demand || ""}
                    onChange={(event) =>
                      setFormData({
                        ...formData,
                        demand: Number(event.target.value),
                      })
                    }
                    className="w-full rounded-lg border border-slate-300 px-3 py-2.5 outline-none focus:border-cyan-600 focus:ring-2 focus:ring-cyan-100"
                  />
                </div>
              </div>

              <div>
                <label className="mb-1.5 block text-sm font-medium text-slate-700">
                  Priority (1–5)
                </label>
                <select
                  value={formData.priority}
                  onChange={(event) =>
                    setFormData({
                      ...formData,
                      priority: Number(event.target.value),
                    })
                  }
                  className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2.5 outline-none focus:border-cyan-600 focus:ring-2 focus:ring-cyan-100"
                >
                  <option value={1}>1 - Lowest</option>
                  <option value={2}>2 - Low</option>
                  <option value={3}>3 - Medium</option>
                  <option value={4}>4 - High</option>
                  <option value={5}>5 - Highest</option>
                </select>
              </div>

              {error && (
                <p className="rounded-lg bg-red-50 p-3 text-sm text-red-600">
                  {error}
                </p>
              )}

              <div className="flex justify-end gap-3 border-t border-slate-100 pt-4">
                <button
                  type="button"
                  onClick={closeForm}
                  className="rounded-lg border border-slate-300 px-4 py-2.5 text-sm font-medium text-slate-700 hover:bg-slate-50"
                >
                  Cancel
                </button>

                <button
                  type="submit"
                  className="flex items-center gap-2 rounded-lg bg-cyan-700 px-4 py-2.5 text-sm font-medium text-white hover:bg-cyan-800"
                >
                  <Save size={17} />
                  {editingId !== null ? "Save Changes" : "Add Zone"}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* CSV Information */}
      <div className="flex items-start gap-3 rounded-xl border border-sky-100 bg-sky-50 p-4">
        <FileSpreadsheet className="mt-0.5 shrink-0 text-sky-700" size={20} />
        <div>
          <p className="text-sm font-semibold text-sky-900">CSV Format</p>
          <p className="mt-1 text-sm text-sky-800">
            Your CSV must contain these columns: zone, crop, demand,
            priority.
          </p>
          <p className="mt-1 text-xs text-sky-700">
            Uploading a CSV replaces the current zone list.
          </p>
        </div>
      </div>
    </div>
  );
}
