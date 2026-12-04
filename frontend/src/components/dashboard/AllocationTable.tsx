import type { ComparisonResult } from "../../types/optimization";
import type { WaterZone } from "../../types/water";

export default function AllocationTable({
  zones,
  results,
}: {
  zones: WaterZone[];
  results: ComparisonResult | null;
}) {
  return (
    <div className="overflow-hidden rounded-xl border border-slate-200 bg-white shadow-sm">
      <div className="border-b border-slate-100 p-5">
        <h3 className="font-semibold text-slate-800">Allocation Schedule</h3>
        <p className="mt-1 text-sm text-slate-500">
          Water distribution by agricultural zone
        </p>
      </div>

      <div className="overflow-x-auto">
        <table className="w-full text-left text-sm">
          <thead className="bg-slate-50 text-xs uppercase text-slate-500">
            <tr>
              <th className="px-5 py-4">Zone</th>
              <th className="px-5 py-4">Crop</th>
              <th className="px-5 py-4">Demand</th>
              <th className="px-5 py-4">QAOA</th>
              <th className="px-5 py-4">VQE</th>
              <th className="px-5 py-4">Greedy</th>
              <th className="px-5 py-4">Simulated Annealing</th>
            </tr>
          </thead>

          <tbody className="divide-y divide-slate-100">
            {results ? (
              zones.map((zone) => {
                const qaoaAllocation = results?.qaoa?.allocations?.find(
                  (allocation) => allocation.zone === zone.zone,
                );
                const vqeAllocation = results?.vqe?.allocations?.find(
                  (allocation) => allocation.zone === zone.zone,
                );
                const greedyAllocation = results.greedy.allocations.find(
                  (allocation) => allocation.zone === zone.zone,
                );
                const annealingAllocation = results.simulatedAnnealing.allocations.find(
                  (allocation) => allocation.zone === zone.zone,
                );

                return (
                  <tr key={zone.id} className="hover:bg-slate-50">
                    <td className="px-5 py-4 font-medium text-slate-800">
                      {zone.zone}
                    </td>
                    <td className="px-5 py-4 text-slate-600">{zone.crop}</td>
                    <td className="px-5 py-4 text-slate-600">
                      {zone.demand} m³
                    </td>
                    <td className="px-5 py-4 font-medium text-cyan-700">
                      {qaoaAllocation ? `${qaoaAllocation.allocatedWater} m³` : "—"}
                    </td>
                    <td className="px-5 py-4 font-medium text-violet-700">
                      {vqeAllocation ? `${vqeAllocation.allocatedWater} m³` : "—"}
                    </td>
                    <td className="px-5 py-4 font-medium text-emerald-700">
                      {greedyAllocation?.allocatedWater ?? 0} m³
                    </td>
                    <td className="px-5 py-4 font-medium text-amber-700">
                      {annealingAllocation?.allocatedWater ?? 0} m³
                    </td>
                  </tr>
                );
              })
            ) : (
              <tr>
                <td colSpan={7} className="px-5 py-8 text-center text-slate-500">
                  Run optimization to view allocation results.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
