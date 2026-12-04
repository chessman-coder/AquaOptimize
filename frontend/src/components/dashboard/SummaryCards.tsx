import { Droplets, Waves, CheckCircle2, AlertCircle } from "lucide-react";
import { useWater } from "../../context/WaterContext";

interface SummaryCard {
  title: string;
  value: number | null;
  description: string;
  icon: typeof Droplets;
  color: string;
  background: string;
}


export default function SummaryCards() {
  const { waterInput, results } = useWater();

  const totalDemand = waterInput.zones.reduce(
    (total, zone) => total + zone.demand,
    0,
  );
  const primaryResult = results?.qaoa ?? results?.greedy;
  const primaryAllocated = primaryResult?.allocations.reduce(
    (total, allocation) => total + allocation.allocatedWater,
    0,
  ) ?? null;

  const summaryCards: SummaryCard[] = [
  {
    title: "Available Water",
    value: waterInput.availableWater,
    description: "Total water supply",
    icon: Droplets,
    color: "text-sky-600",
    background: "bg-sky-50",
  },
  {
    title: "Total Demand",
    value: totalDemand,
    description: "Required agricultural water",
    icon: Waves,
    color: "text-amber-600",
    background: "bg-amber-50",
  },
  {
    title: "Allocated Water",
    value: primaryAllocated,
    description: results?.qaoa ? "Total water allocated by QAOA" : "Total water allocated by Greedy",
    icon: CheckCircle2,
    color: "text-emerald-600",
    background: "bg-emerald-50",
  },
  {
    title: "Unmet Demand",
    value: primaryResult?.unmetDemand ?? null,
    description: results?.qaoa ? "QAOA demand left unmet" : "Greedy demand left unmet",
    icon: AlertCircle,
    color: "text-red-600",
    background: "bg-red-50",
  },
];

  return (
    <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
      {summaryCards.map((card) => {
        const Icon = card.icon;

        return (
          <div
            key={card.title}
            className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm"
          >
            <div className="flex items-center justify-between">
              <p className="text-sm font-medium text-slate-500">{card.title}</p>

              <div className={`rounded-lg p-2 ${card.background}`}>
                <Icon size={21} className={card.color} />
              </div>
            </div>

            <h3 className="mt-4 text-2xl font-bold text-slate-800">
              {card.value === null ? "—" : `${card.value} m³`}
            </h3>

            <p className="mt-1 text-xs text-slate-400">
              {card.value === null &&
              (card.title === "Allocated Water" ||
                card.title === "Unmet Demand")
                ? "Run optimization to calculate"
                : card.description}
            </p>
          </div>
        );
      })}
    </div>
  );
}
