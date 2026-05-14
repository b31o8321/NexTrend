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

export interface Event {
  id: number;
  title: string;
  summary: string;
  category: string;
  entities: Record<string, string[]>;
  macro_score: number;
  personal_score: number;
  impact_analysis: string | null;
  first_seen_at: string;
}

export interface Digest {
  id: number;
  date: string;
  content_md: string;
  generated_at: string;
}
