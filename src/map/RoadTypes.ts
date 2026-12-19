export interface GeoPoint { latitude: number; longitude: number; elevationM?: number; }
export type RoadClass = "motorway" | "trunk" | "primary" | "secondary" | "terminal";
export interface RoadNode { id: string; position: GeoPoint; outgoingEdgeIds: string[]; }
export interface RoadEdge {
  id: string; sourceWayId: string; from: string; to: string;
  geometry: GeoPoint[]; roadClass: RoadClass; widthM: number; lanes: number;
  lengthM: number; speedLimitKmh?: number; surface: string;
  direction: "oneway" | "both"; bridge: boolean; tunnel: boolean; toll: boolean;
  restrictions?: string[]; chunkIds: string[];
}
export interface RoadChunk { id: string; origin: GeoPoint; edges: RoadEdge[]; neighbouringChunks: string[]; }
export interface Terminal { id: string; city: string; name: string; nodeId: string; position: GeoPoint; }
export interface JourneyPlan {
  origin: Terminal; destination: Terminal; intermediateStops: Terminal[];
  edgeIds: string[]; distanceM: number; estimatedSeconds: number; estimatedFuelLitres: number;
}
