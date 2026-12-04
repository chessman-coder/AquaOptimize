import {
  createContext,
  useContext,
  useState,
  type Dispatch,
  type ReactNode,
  type SetStateAction,
} from "react";

import type { WaterInput } from "../types/water";
import type {
  ComparisonResult,
  OptimizationSettings,
} from "../types/optimization";
import { DEFAULT_OPTIMIZATION_SETTINGS } from "../constants/optimization";

interface WaterContextType {
  waterInput: WaterInput;
  setWaterInput: (data: WaterInput) => void;
  results: ComparisonResult | null;
  setResults: (data: ComparisonResult | null) => void;
  // Kept here (not in the page) so they survive switching screens.
  optimizationSettings: OptimizationSettings;
  setOptimizationSettings: Dispatch<SetStateAction<OptimizationSettings>>;
  isOptimizationRunning: boolean;
  setIsOptimizationRunning: (running: boolean) => void;
}

const WaterContext = createContext<WaterContextType | undefined>(undefined);

export function WaterProvider({ children }: { children: ReactNode }) {
  const [waterInput, setWaterInput] = useState<WaterInput>({
    availableWater: 0,
    zones: [],
  });

  const [results, setResults] = useState<ComparisonResult | null>(null);
  const [optimizationSettings, setOptimizationSettings] =
    useState<OptimizationSettings>(DEFAULT_OPTIMIZATION_SETTINGS);
  const [isOptimizationRunning, setIsOptimizationRunning] = useState(false);

  return (
    <WaterContext.Provider
      value={{
        waterInput,
        setWaterInput,
        results,
        setResults,
        optimizationSettings,
        setOptimizationSettings,
        isOptimizationRunning,
        setIsOptimizationRunning,
      }}
    >
      {children}
    </WaterContext.Provider>
  );
}

export function useWater() {
  const context = useContext(WaterContext);

  if (!context) {
    throw new Error("useWater must be used inside WaterProvider");
  }

  return context;
}
