export interface Holding {
  id: number;
  code: string;
  name: string;
  shares: number;
  cost_price: number | null;
  asset_type: string;
  sector_breakdown: Record<string, number> | null;
  top_holdings: string[] | null;
  last_synced_at: string | null;
}
