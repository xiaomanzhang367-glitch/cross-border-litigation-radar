export interface UserOut {
  id: number;
  email: string;
  display_name: string | null;
  role: string;
}

export interface Court {
  id: number;
  courtlistener_id: string;
  full_name: string;
  jurisdiction: string;
  citation_string: string | null;
}

export interface UsccRecord {
  matched: boolean;
  provider: string;
  uscc: string | null;
  name_cn: string | null;
  province: string | null;
  city: string | null;
  address: string | null;
  legal_representative: string | null;
  registered_capital: string | null;
  business_scope: string | null;
  company_type: string | null;
  confidence: number;
  evidence: string[] | null;
  manual_verify_url: string | null;
}

export interface Party {
  id: number;
  name: string;
  party_type: string | null;
  uscc_record: UsccRecord | null;
}

export interface ChinaSignal {
  is_china: boolean;
  confidence: number;
  matched_parties: { name: string; confidence: number; reasons: string[] }[] | null;
  reasons: string[] | null;
}

export interface RiskScore {
  score: number;
  tier: "LOW" | "MID" | "HIGH" | "CRITICAL";
  factors: { factor: string; weight: number; label: string }[] | null;
  answer_deadline: string | null;
}

export interface DocketListItem {
  id: number;
  docket_number: string | null;
  case_name: string;
  nature_of_suit: string | null;
  date_filed: string | null;
  court: Court | null;
  china_signal: ChinaSignal | null;
  risk_score: RiskScore | null;
  defendant_count: number;
}

export interface DocketDetail extends DocketListItem {
  cause: string | null;
  assigned_to_str: string | null;
  absolute_url: string | null;
  parties: Party[];
}

export interface DocketListResponse {
  total: number;
  items: DocketListItem[];
}

export interface WatchlistOut {
  id: number;
  label: string;
  keyword: string;
  kind: string;
  active: boolean;
  created_at: string;
}

export interface AlertOut {
  id: number;
  watchlist_id: number;
  docket_id: number;
  tier: RiskScore["tier"];
  status: string;
  matched_snippet: string | null;
  dispatched_at: string | null;
  created_at: string;
  docket: DocketListItem | null;
}

export interface LawFirmOut {
  id: number;
  name: string;
  region: string;
  specialties: string[] | null;
  contact_email: string | null;
  website: string | null;
  description: string | null;
}

export interface CaseLeadOut {
  id: number;
  docket_id: number;
  law_firm_id: number | null;
  status: string;
  notes: string | null;
}

export interface ServiceDefectChecklist {
  docket_id: number;
  generated_by: string;
  markdown: string;
  items: {
    key: string;
    title: string;
    description: string;
    applies: boolean;
    severity: "critical" | "warn" | "info";
  }[];
}
