import { createContext, useContext, useState, type ReactNode } from "react";

import type { WaterInput } from "../types/water";
import type { ComparisonResult } from "../types/optimization";

interface WaterContextType {
  waterInput: WaterInput;
  setWaterInput: (data: WaterInput) => void;
  results: ComparisonResult | null;
  setResults: (data: ComparisonResult | null) => void;
}

const WaterContext = createContext<WaterContextType | undefined>(undefined);

export function WaterProvider({ children }: { children: ReactNode }) {
  const [waterInput, setWaterInput] = useState<WaterInput>({
    availableWater: 0,
    zones: [],
  });

  const [results, setResults] = useState<ComparisonResult | null>(null);

  return (
    <WaterContext.Provider
      value={{
        waterInput,
        setWaterInput,
        results,
        setResults,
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
