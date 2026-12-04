
export interface WaterZone {
  id: number;
  zone: string;
  crop: string;
  demand: number;
  priority: number;
}

export interface WaterInput {
  availableWater: number;
  zones: WaterZone[];
}

export interface WaterInputRequest {
  availableWater: number;
  zones: Omit<WaterZone, "id">[];
}
