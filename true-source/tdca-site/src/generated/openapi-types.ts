/* USAP2-001 P0-3：由 public/openapi.json 自动生成；⛔ 手改。 */

export type ValidationError = {
  "loc": Array<string | number>;
  "msg": string;
  "type": string;
};

export type ErrorResponse = {
  "detail": string;
} | {
  "detail": Array<ValidationError>;
};

export type DeclarationList = Array<string>;

export type RulePackSummary = {
  "pack": string;
  "version": string;
  "rule_count": number;
};

export type OwnerCardSummary = {
  "card_id": string;
  "latest_version": number;
  "version_count": number;
};

export type TimeWindow = {
  "start"?: (string) | null;
  "end"?: (string) | null;
};

export type PublicFlags = {
  "have"?: boolean;
  "bounds"?: boolean;
  "wish"?: boolean;
};

export type HaveDomain = {
  "items"?: Array<string>;
  "domain"?: (string) | null;
};

export type BoundsDomain = {
  "region"?: (string) | null;
  "time_window"?: TimeWindow | null;
  "amount_cap"?: (number) | null;
  "non_transferables"?: Array<string>;
};

export type WishDomain = {
  "consideration"?: (Array<string>) | null;
  "accepts_mediation"?: (boolean) | null;
  "public_flags"?: PublicFlags | null;
};

export type OwnerCardInput = {
  "have"?: HaveDomain | null;
  "bounds"?: BoundsDomain | null;
  "wish"?: WishDomain | null;
};

export type OwnerCardVersion = {
  "version": number;
  "have": HaveDomain | null;
  "bounds": BoundsDomain | null;
  "wish": WishDomain | null;
  "public_flags": PublicFlags;
  "created_at": string;
};

export type CardReceipt = {
  "outcome": "ok";
  "declarations": DeclarationList;
  "card_id": string;
  "version": number;
  "created_at": string;
  "append_only": boolean;
};

export type DelegationTerm = {
  "term_start": (string) | null;
  "term_end": (string) | null;
  "term_text": string;
  "scope_text": string;
};

export type DelegationEvent = {
  "event": "grant" | "revoke";
  "at": string;
};

export type VerdictBasis = {
  "rule_id": string;
  "title": string;
  "quote": string;
  "source": string;
  "rule_pack_version": string;
};

export type GrantInput = {
  "term_start"?: (string) | null;
  "term_end"?: (string) | null;
};

export type VerdictInput = unknown | unknown;

export type PublicTextPostInput = {
  "body": string;
  "page"?: (string) | null;
};

export type CluePoolInput = {
  "body": string;
  "page"?: (string) | null;
};

export type EmptyObject = Record<string, unknown>;

export type get_api_public_cchk_rules_Response = {
  "pack"?: string;
  "rule_pack_version"?: string;
  "pack_status"?: string;
  "rule_count"?: number;
  "digest"?: string;
  "source"?: {
  "family"?: string;
  "doc_filename"?: string;
  "doc_slug"?: string;
  "doc_sha256"?: string;
  "doc_sha256_16"?: string;
  "doc_api_url"?: string;
  "doc_page_url"?: string;
  [key: string]: unknown;
};
  "disclaimer"?: string;
  "check_not_verdict"?: string;
  "formal_face_note"?: string;
  "rate_limit"?: {
  "limit_per_minute"?: number;
  "window_seconds"?: number;
  "scope"?: string;
  "over_limit_status"?: number;
  "text"?: string;
  [key: string]: unknown;
};
  "online_check"?: boolean;
  "auth"?: string;
  "endpoint_paths"?: Array<string>;
  "rules"?: Array<{
  "rule_id"?: string;
  "title"?: string;
  "law_source"?: string;
  "article"?: string;
  "version"?: string;
  "verification_level"?: string;
  "on_fail"?: string;
  "owner"?: string;
  "element_class"?: string;
  "law_layer"?: string;
  "applies_to"?: string;
  "rule_api"?: string;
  "source_doc_url"?: string;
  "source_doc_page"?: string;
  [key: string]: unknown;
}>;
  "permission"?: string;
  "data_source"?: string;
  "schema_version"?: string;
  [key: string]: unknown;
};

export type get_api_public_docs_family_Response = {
  "family"?: string;
  "count"?: number;
  "source"?: string;
  "principle"?: string;
  "documents"?: Array<{
  "family"?: string;
  "slug"?: string;
  "filename"?: string;
  "display_name"?: string;
  "version"?: (string) | null;
  "bytes"?: number;
  "sha256"?: string;
  "sha256_16"?: string;
  "effective_status"?: string;
  "effective_source"?: string;
  "repo_commit"?: string;
  [key: string]: unknown;
}>;
  "permission"?: string;
  "data_source"?: string;
  "schema_version"?: string;
  [key: string]: unknown;
};

export type get_api_public_docs_family_slug_Response = {
  "family"?: string;
  "slug"?: string;
  "filename"?: string;
  "display_name"?: string;
  "version"?: string;
  "bytes"?: number;
  "sha256"?: string;
  "sha256_16"?: string;
  "effective_status"?: string;
  "effective_source"?: string;
  "repo_commit"?: string;
  "content"?: string;
  [key: string]: unknown;
};

export type get_api_public_docs_regulation_E4_B8_9A_E5_8A_A1_E7_AB_AF_E8_8A_82_E7_82_B9_E6_8E_A5_E5_85_A5_E4_B8_8E_E5_90_8C_E6_9E_84_E5_A5_91_E7_BA_A6_E6_9D_A1_E4_BE_8B_EF_BC_88_E6_9C_BA_E8_AF_BB_E7_89_88_C2_B7_E5_AF_B9_E5_A4_96_E5_85_AC_E5_BC_80_E7_89_88_C2_B7V1_0_EF_BC_89_Response = {
  "family"?: string;
  "slug"?: string;
  "filename"?: string;
  "display_name"?: string;
  "version"?: string;
  "bytes"?: number;
  "sha256"?: string;
  "sha256_16"?: string;
  "effective_status"?: string;
  "effective_source"?: string;
  "repo_commit"?: string;
  "content"?: string;
  "permission"?: string;
  "data_source"?: string;
  "schema_version"?: string;
  [key: string]: unknown;
};

export type get_api_public_registrations_Response = {
  "face"?: string;
  "count"?: number;
  "items"?: Array<{
  "record_id"?: string;
  "title"?: string;
  "family"?: string;
  "content_sha256_16"?: string;
  "registered_at"?: string;
  "nca_ref"?: string;
  "status"?: string;
  [key: string]: unknown;
}>;
  "labels"?: Array<string>;
  "proof_boundary"?: {
  "provable"?: string;
  "not_provable"?: string;
  [key: string]: unknown;
};
  "permission"?: string;
  "data_source"?: string;
  "schema_version"?: string;
  [key: string]: unknown;
};

export type get_api_public_registrations_record_id_Response = {
  "face"?: string;
  "family"?: string;
  "fields"?: {
  "ownership_info"?: {
  "登记题名"?: string;
  "登记记录号"?: string;
  "内容哈希短值"?: string;
  "字节数"?: number;
  "登记时间戳"?: string;
  "链上序号"?: string;
  "来源路径"?: string;
  [key: string]: unknown;
};
  "authorization_info"?: string;
  "authorization_status"?: string;
  "access_method"?: string;
  [key: string]: unknown;
};
  "note_section"?: string;
  "record_meta"?: {
  "提交主体标识"?: string;
  "表达形式"?: string;
  "法域归口"?: string;
  "登记状态"?: string;
  "updated_at"?: string;
  [key: string]: unknown;
};
  "labels"?: Array<string>;
  "proof_boundary"?: {
  "provable"?: string;
  "not_provable"?: string;
  [key: string]: unknown;
};
  [key: string]: unknown;
};

export type get_api_site_error_reports_count_Response = {
  "count"?: number;
  "data_nature"?: string;
  "permission"?: string;
  "data_source"?: string;
  "schema_version"?: string;
  [key: string]: unknown;
};

export type get_api_v1_acceptance_verdicts_Response = {
  "data"?: {
  "count"?: number;
  "verdicts"?: Array<{
  "subject_type"?: string;
  "subject_ref"?: string;
  "verdict"?: string;
  "decided_at"?: string;
  "evidence_nca_id"?: string;
  [key: string]: unknown;
}>;
  "note"?: string;
  [key: string]: unknown;
};
  "nca_watermark"?: string;
  "ts"?: string;
  "data_nature"?: string;
  "permission"?: string;
  "data_source"?: string;
  "schema_version"?: string;
  [key: string]: unknown;
};

export type get_api_v1_announcements_list_Response = {
  "data"?: {
  "count"?: number;
  "announcements"?: Array<{
  "announcement_id"?: string;
  "title"?: string;
  "body"?: string;
  "published_at"?: string;
  "target"?: string;
  [key: string]: unknown;
}>;
  "items"?: Array<{
  "announcement_id"?: string;
  "title"?: string;
  "body"?: string;
  "published_at"?: string;
  "target"?: string;
  [key: string]: unknown;
}>;
  "total"?: number;
  "note"?: string;
  [key: string]: unknown;
};
  "nca_watermark"?: string;
  "ts"?: string;
  "data_nature"?: string;
  "permission"?: string;
  "data_source"?: string;
  "schema_version"?: string;
  [key: string]: unknown;
};

export type get_api_v1_assets_five_orders_Response = {
  "data"?: {
  "assets"?: Array<{
  "order"?: number;
  "name"?: string;
  "desc"?: string;
  "count"?: number;
  [key: string]: unknown;
}>;
  "items"?: Array<{
  "order"?: number;
  "name"?: string;
  "desc"?: string;
  "count"?: number;
  [key: string]: unknown;
}>;
  "total"?: number;
  "note"?: string;
  [key: string]: unknown;
};
  "nca_watermark"?: string;
  "ts"?: string;
  "data_nature"?: string;
  "permission"?: string;
  "data_source"?: string;
  "schema_version"?: string;
  [key: string]: unknown;
};

export type get_api_v1_attestation_history_Response = {
  "data"?: {
  "events"?: Array<{
  "time"?: string;
  "event_type"?: string;
  "status"?: string;
  "summary"?: string;
  [key: string]: unknown;
}>;
  "total"?: number;
  "note"?: string;
  [key: string]: unknown;
};
  "nca_watermark"?: string;
  "ts"?: string;
  "data_nature"?: string;
  "permission"?: string;
  "data_source"?: string;
  "schema_version"?: string;
  [key: string]: unknown;
};

export type get_api_v1_attestation_queue_Response = {
  "data"?: {
  "queue"?: Array<unknown>;
  "total"?: number;
  "note"?: string;
  [key: string]: unknown;
};
  "nca_watermark"?: string;
  "ts"?: string;
  "data_nature"?: string;
  "permission"?: string;
  "data_source"?: string;
  "schema_version"?: string;
  [key: string]: unknown;
};

export type get_api_v1_audit_chain_public_Response = {
  "data"?: {
  "meta"?: {
  "what"?: string;
  "authority"?: string;
  "generated_at"?: string;
  "read_mode"?: string;
  "records"?: number;
  "coverage"?: {
  "from_gseq"?: string;
  "segment"?: string;
  "segment_head_prev_nca"?: string;
  "excluded_records"?: number;
  "excluded_reason"?: string;
  "in_scope_prefix_rule"?: string;
  [key: string]: unknown;
};
  "records_digest_sha256"?: string;
  "canonical_rule"?: string;
  "chain_algorithm"?: string;
  "self_sha256_full_scope"?: {
  "statement"?: string;
  "full_available_from_gseq"?: string;
  "records_with_full"?: number;
  "records_without_full"?: number;
  "prior_segment_evidence_limit"?: string;
  "basis"?: string;
  [key: string]: unknown;
};
  "fields_disclosed"?: Array<string>;
  "fields_withheld"?: Array<string>;
  "can_prove"?: Array<string>;
  "cannot_prove"?: Array<string>;
  "pagination_note"?: string;
  [key: string]: unknown;
};
  "records"?: Array<{
  "nca_id"?: string;
  "gseq"?: string;
  "chain_id"?: string;
  "prev_nca"?: string;
  "self_sha256_16"?: string;
  "self_sha256_full"?: (string) | null;
  "artifacts"?: Array<{
  "i"?: number;
  "sha256_16"?: string;
  "sha256_full"?: string;
  [key: string]: unknown;
}>;
  [key: string]: unknown;
}>;
  [key: string]: unknown;
};
  "nca_watermark"?: string;
  "ts"?: string;
  "data_nature"?: string;
  "permission"?: string;
  "data_source"?: string;
  "schema_version"?: string;
  [key: string]: unknown;
};

export type get_api_v1_audit_ledger_public_Response = {
  "data"?: {
  "events"?: Array<{
  "event_id"?: string;
  "type"?: string;
  "rec_hash"?: string;
  "prev_hash"?: string;
  [key: string]: unknown;
}>;
  "items"?: Array<{
  "event_id"?: string;
  "type"?: string;
  "rec_hash"?: string;
  "prev_hash"?: string;
  [key: string]: unknown;
}>;
  "total"?: number;
  "next_cursor"?: string;
  "note"?: string;
  [key: string]: unknown;
};
  "nca_watermark"?: string;
  "ts"?: string;
  "data_nature"?: string;
  "permission"?: string;
  "data_source"?: string;
  "schema_version"?: string;
  [key: string]: unknown;
};

export type get_api_v1_audit_nca_nca_id_Response = {
  "data"?: {
  "nca_id"?: string;
  "prev_nca"?: string;
  "rec_hash"?: string;
  "prev_hash"?: string;
  "anchor_ok"?: number;
  "detached"?: number;
  "detach_reason"?: string;
  "sha256_8"?: string;
  "artifact_sha256"?: unknown;
  "artifact_sha256_16"?: unknown;
  "recalc_method"?: string;
  [key: string]: unknown;
};
  "nca_watermark"?: string;
  [key: string]: unknown;
};

export type get_api_v1_audit_nca_nca_id_recalc_Response = {
  "data"?: {
  "nca_id"?: string;
  "sha256"?: unknown;
  "prev_nca"?: string;
  "self_sha256_16"?: string;
  "recalc_method"?: string;
  [key: string]: unknown;
};
  "nca_watermark"?: string;
  "ts"?: string;
  "data_nature"?: string;
  [key: string]: unknown;
};

export type get_api_v1_clue_pool_count_Response = {
  "by_status"?: {
  "未认定"?: number;
  [key: string]: unknown;
};
  "total"?: number;
  "note"?: string;
  "permission"?: string;
  "data_source"?: string;
  "schema_version"?: string;
  [key: string]: unknown;
};

export type get_api_v1_dual_channel_Response = Array<{
  "domain"?: string;
  "human_path"?: string;
  "machine_path"?: string;
  "machine_note"?: string;
  "shared_backend"?: boolean;
  "equivalence_type"?: string;
  "single_side_reason"?: string;
  "updated_at"?: string;
  "institution_ref"?: string;
  "institution_equivalent"?: boolean;
  [key: string]: unknown;
}>;

export type get_api_v1_formal_conclusion_catalog_Response = {
  "data"?: {
  "count"?: number;
  "conclusions"?: Array<{
  "claim_text"?: string;
  "data_nature"?: string;
  "scope_summary"?: string;
  [key: string]: unknown;
}>;
  "items"?: Array<{
  "claim_text"?: string;
  "data_nature"?: string;
  "scope_summary"?: string;
  [key: string]: unknown;
}>;
  "total"?: number;
  "note"?: string;
  [key: string]: unknown;
};
  "nca_watermark"?: string;
  "ts"?: string;
  "data_nature"?: string;
  "permission"?: string;
  "data_source"?: string;
  "schema_version"?: string;
  [key: string]: unknown;
};

export type get_api_v1_governance_baseline_Response = {
  "data"?: {
  "as_of"?: string;
  "generated_at"?: string;
  "projection_built_at"?: string;
  "nca_registry_as_of"?: string;
  "data_nature"?: string;
  "data_nature_note"?: string;
  "baseline"?: {
  "id"?: string;
  "name"?: string;
  "version"?: string;
  "effective_at"?: string;
  "status"?: string;
  "status_label"?: string;
  "fail_closed"?: boolean;
  "status_reasons"?: Array<string>;
  "next_review"?: string;
  "signed"?: boolean;
  "digest"?: string;
  "as_of"?: string;
  [key: string]: unknown;
};
  "pillar"?: {
  "id"?: string;
  "version"?: string;
  "effective_at"?: string;
  "current"?: boolean;
  "baseline_pillar_version"?: string;
  "signed"?: boolean;
  [key: string]: unknown;
};
  "members"?: Array<{
  "id"?: string;
  "name"?: string;
  "role"?: string;
  "version"?: string;
  "file_version"?: string;
  "effective"?: string;
  "status"?: string;
  "public"?: boolean;
  [key: string]: unknown;
}>;
  "counts"?: {
  "current"?: number;
  "retired"?: unknown;
  "pending"?: number;
  "name_conflicts"?: unknown;
  [key: string]: unknown;
};
  "counts_meta"?: {
  "ledger_version"?: string;
  "ledger_as_of"?: string;
  "ledger_rows"?: number;
  "scope"?: string;
  "retired_note"?: string;
  "name_conflicts_note"?: string;
  "pending_note"?: string;
  [key: string]: unknown;
};
  "last_check"?: {
  "at"?: string;
  "result"?: string;
  "overdue_days"?: number;
  "days_since_last_check"?: number;
  "ledger_as_of"?: string;
  [key: string]: unknown;
};
  "triggers_hit"?: Array<string>;
  "triggers"?: {
  "TR-1"?: {
  "hit"?: unknown;
  "basis"?: string;
  [key: string]: unknown;
};
  "TR-2"?: {
  "hit"?: boolean;
  "basis"?: string;
  [key: string]: unknown;
};
  "TR-3"?: {
  "hit"?: boolean;
  "basis"?: string;
  [key: string]: unknown;
};
  [key: string]: unknown;
};
  "triggers_note"?: string;
  "cycle_rule"?: {
  "as_of"?: string;
  "mode"?: string;
  "trigger_defs"?: {
  "TR-1"?: string;
  "TR-2"?: string;
  "TR-3"?: string;
  [key: string]: unknown;
};
  "workday_limit"?: number;
  [key: string]: unknown;
};
  "readings"?: {
  "inflation"?: unknown;
  "ossification"?: number;
  "failure"?: unknown;
  [key: string]: unknown;
};
  "readings_note"?: {
  "inflation"?: string;
  "ossification"?: string;
  "failure"?: string;
  [key: string]: unknown;
};
  "runtime"?: {
  "deliveries"?: number;
  "tax_settled"?: string;
  "fused"?: number;
  "fail_closed"?: number;
  "theta"?: number;
  "data_nature"?: string;
  [key: string]: unknown;
};
  "runtime_complete"?: boolean;
  "provenance"?: {
  "baseline"?: {
  "as_of"?: string;
  "source"?: string;
  "endpoint"?: string;
  [key: string]: unknown;
};
  "pillar"?: {
  "as_of"?: string;
  "source"?: string;
  "endpoint"?: string;
  [key: string]: unknown;
};
  "members"?: {
  "as_of"?: string;
  "source"?: string;
  "endpoint"?: string;
  [key: string]: unknown;
};
  "counts"?: {
  "as_of"?: string;
  "source"?: string;
  "endpoint"?: string;
  [key: string]: unknown;
};
  "last_check"?: {
  "as_of"?: string;
  "source"?: string;
  "endpoint"?: string;
  [key: string]: unknown;
};
  "readings"?: {
  "as_of"?: string;
  "source"?: string;
  "endpoint"?: string;
  [key: string]: unknown;
};
  "triggers"?: {
  "as_of"?: string;
  "source"?: string;
  "endpoint"?: string;
  [key: string]: unknown;
};
  "runtime"?: {
  "as_of"?: string;
  "source"?: string;
  "endpoint"?: string;
  [key: string]: unknown;
};
  [key: string]: unknown;
};
  "can_prove"?: Array<string>;
  "cannot_prove"?: Array<string>;
  "sources"?: Array<{
  "label"?: string;
  "sha256_16"?: string;
  "as_of"?: string;
  "nca_registered"?: (boolean) | null;
  [key: string]: unknown;
}>;
  [key: string]: unknown;
};
  "nca_watermark"?: string;
  "ts"?: string;
  "data_nature"?: string;
  "permission"?: string;
  "data_source"?: string;
  "schema_version"?: string;
  [key: string]: unknown;
};

export type get_api_v1_health_Response = {
  "status"?: string;
  "time"?: string;
  "version"?: string;
  "deps"?: {
  "db"?: string;
  [key: string]: unknown;
};
  "permission"?: string;
  "data_source"?: string;
  "schema_version"?: string;
  [key: string]: unknown;
};

export type get_api_v1_knowledge_terms_Response = {
  "data"?: {
  "terms"?: Array<{
  "term"?: string;
  "def"?: string;
  "source"?: string;
  [key: string]: unknown;
}>;
  "items"?: Array<{
  "term"?: string;
  "def"?: string;
  "source"?: string;
  [key: string]: unknown;
}>;
  "total"?: number;
  "note"?: string;
  [key: string]: unknown;
};
  "nca_watermark"?: string;
  "ts"?: string;
  "data_nature"?: string;
  "permission"?: string;
  "data_source"?: string;
  "schema_version"?: string;
  [key: string]: unknown;
};

export type get_api_v1_library_family_Response = {
  "data"?: {
  "family"?: string;
  "name"?: string;
  "items"?: Array<{
  "slug"?: string;
  "title"?: string;
  "synced_at"?: string;
  "has_content"?: boolean;
  [key: string]: unknown;
}>;
  "note"?: string;
  [key: string]: unknown;
};
  "nca_watermark"?: string;
  "ts"?: string;
  "data_nature"?: string;
  "permission"?: string;
  "data_source"?: string;
  "schema_version"?: string;
  [key: string]: unknown;
};

export type get_api_v1_library_family_slug_Response = {
  "data"?: {
  "family"?: string;
  "slug"?: string;
  "title"?: string;
  "body_md"?: string;
  "source_path"?: string;
  "synced_at"?: string;
  "note"?: string;
  [key: string]: unknown;
};
  "nca_watermark"?: string;
  "ts"?: string;
  "data_nature"?: string;
  "permission"?: string;
  "data_source"?: string;
  "schema_version"?: string;
  [key: string]: unknown;
};

export type get_api_v1_library_families_Response = {
  "data"?: {
  "items"?: Array<{
  "family"?: string;
  "name"?: string;
  "count"?: number;
  [key: string]: unknown;
}>;
  "total"?: number;
  "note"?: string;
  [key: string]: unknown;
};
  "nca_watermark"?: string;
  "ts"?: string;
  "data_nature"?: string;
  "permission"?: string;
  "data_source"?: string;
  "schema_version"?: string;
  [key: string]: unknown;
};

export type get_api_v1_market_admin_public_listings_Response = {
  "data"?: {
  "count"?: number;
  "listings"?: Array<unknown>;
  "note"?: string;
  [key: string]: unknown;
};
  "nca_watermark"?: string;
  "ts"?: string;
  "data_nature"?: string;
  "permission"?: string;
  "data_source"?: string;
  "schema_version"?: string;
  [key: string]: unknown;
};

export type get_api_v1_market_sim_chains_Response = {
  "data"?: {
  "simulated"?: boolean;
  "count"?: number;
  "runs"?: Array<{
  "run_id"?: string;
  "result"?: string;
  "offer"?: {
  "seller_ref"?: string;
  "asset_summary"?: string;
  "scene"?: string;
  "price_points"?: number;
  [key: string]: unknown;
};
  "steps"?: Array<{
  "step"?: string;
  "ok"?: boolean;
  "detail"?: string;
  "nca_ref"?: string;
  "simulated"?: boolean;
  [key: string]: unknown;
}>;
  "created_at"?: string;
  [key: string]: unknown;
}>;
  "note"?: string;
  [key: string]: unknown;
};
  "nca_watermark"?: string;
  "ts"?: string;
  "data_nature"?: string;
  "permission"?: string;
  "data_source"?: string;
  "schema_version"?: string;
  [key: string]: unknown;
};

export type get_api_v1_notifier_mrcr_status_Response = {
  "data"?: {
  "roles"?: Array<{
  "role"?: string;
  "tdid"?: string;
  "permissions"?: Array<unknown>;
  "status"?: string;
  "scene"?: string;
  "audit_count"?: number;
  [key: string]: unknown;
}>;
  "engine_tests"?: string;
  "note"?: string;
  [key: string]: unknown;
};
  "nca_watermark"?: string;
  "ts"?: string;
  "data_nature"?: string;
  "permission"?: string;
  "data_source"?: string;
  "schema_version"?: string;
  [key: string]: unknown;
};

export type get_api_v1_regulations_index_Response = {
  "data"?: {
  "simulated"?: boolean;
  "index_dir"?: string;
  "principle"?: string;
  "regulations"?: Array<{
  "key"?: string;
  "name"?: string;
  "doc_id"?: string;
  "present"?: boolean;
  "files"?: Array<{
  "filename"?: string;
  "sha256_8"?: string;
  "bytes"?: number;
  [key: string]: unknown;
}>;
  "index_dir"?: string;
  "note"?: string;
  "version"?: string;
  "version_source"?: string;
  "effective_status"?: string;
  "effective_source"?: string;
  [key: string]: unknown;
}>;
  "effective_coverage"?: {
  "total"?: number;
  "documented"?: number;
  "missing"?: number;
  "documents"?: Array<{
  "filename"?: string;
  "effective_status"?: string;
  "effective_source"?: string;
  [key: string]: unknown;
}>;
  "missing_basis"?: Array<string>;
  "source"?: string;
  [key: string]: unknown;
};
  "note"?: string;
  [key: string]: unknown;
};
  "nca_watermark"?: string;
  "ts"?: string;
  "data_nature"?: string;
  "permission"?: string;
  "data_source"?: string;
  "schema_version"?: string;
  [key: string]: unknown;
};

export type get_api_v1_sandbox_sea_status_Response = {
  "data"?: {
  "sea"?: Array<{
  "requirement"?: string;
  "status"?: string;
  "note"?: string;
  [key: string]: unknown;
}>;
  "all_green"?: boolean;
  "note"?: string;
  [key: string]: unknown;
};
  "nca_watermark"?: string;
  "ts"?: string;
  "data_nature"?: string;
  "permission"?: string;
  "data_source"?: string;
  "schema_version"?: string;
  [key: string]: unknown;
};

export type get_api_v1_three_state_negative_space_Response = {
  "version"?: string;
  "purpose"?: string;
  "wording_note"?: string;
  "categories"?: Array<string>;
  "operators"?: Array<{
  "symbol"?: string;
  "name"?: string;
  "desc"?: string;
  [key: string]: unknown;
}>;
  "cells"?: Array<{
  "category"?: string;
  "operator"?: string;
  "status"?: string;
  "clauses"?: Array<{
  "text"?: string;
  "basis_doc"?: string;
  "basis_ref"?: string;
  "basis_volume"?: string;
  "basis_sha256_16"?: string;
  "basis_commit"?: string;
  "anchor"?: string;
  "strength"?: string;
  [key: string]: unknown;
}>;
  "note"?: string;
  "note_basis_doc"?: string;
  "note_basis_ref"?: string;
  "note_basis_volume"?: string;
  [key: string]: unknown;
}>;
  "human_judged"?: {
  "title"?: string;
  "items"?: Array<{
  "situation"?: string;
  "trigger"?: string;
  "basis_ref"?: string;
  [key: string]: unknown;
}>;
  [key: string]: unknown;
};
  "permission"?: string;
  "data_source"?: string;
  "schema_version"?: string;
  [key: string]: unknown;
};

export type get_api_v1_three_state_sandbox_Response = {
  "version"?: string;
  "purpose"?: string;
  "feasible_domain"?: {
  "source_one"?: {
  "name"?: string;
  "detail"?: string;
  [key: string]: unknown;
};
  "source_two"?: {
  "name"?: string;
  "detail"?: string;
  [key: string]: unknown;
};
  "gate"?: {
  "name"?: string;
  "detail"?: string;
  [key: string]: unknown;
};
  [key: string]: unknown;
};
  "dimensions"?: Array<{
  "key"?: string;
  "name"?: string;
  "reads"?: Array<string>;
  "evidence"?: Array<{
  "type"?: string;
  "label"?: string;
  "sha256_16"?: (string) | null;
  "ref"?: string;
  "volume"?: string;
  "commit"?: string;
  "note"?: string;
  [key: string]: unknown;
}>;
  "unsolved"?: string;
  [key: string]: unknown;
}>;
  "permission"?: string;
  "data_source"?: string;
  "schema_version"?: string;
  [key: string]: unknown;
};

export type get_api_public_registrations_record_id_evidence_Response = {
  "用途声明": string;
  "栏一_件名与路径": {
  "件名（净名）": string;
  "路径": string;
};
  "栏二_内容哈希与字节": {
  "sha256 全值"?: (string) | null;
  "sha256 短值"?: (string) | null;
  "字节数"?: (number) | null;
};
  "栏三_登记时间戳与记录号": {
  "登记时间戳": string;
  "登记记录号": string;
};
  "栏四_链段": {
  "当条链号"?: (string) | null;
  "前序衔接"?: (string) | null;
  "链记录时间"?: (string) | null;
  "当条自哈希"?: (string) | null;
  "前序哈希"?: (string) | null;
};
};

export type MarketPublicListing = {
  "listing_id"?: string;
  "权属信息"?: {
  "ownership_record_id"?: string;
  "owner_alias"?: string;
};
  "资产类型"?: {
  "expression_form"?: string;
};
  "授权信息"?: {
  "scene"?: string;
  "scope_note"?: string;
  "term_note"?: string;
  "sandbox"?: boolean;
};
  "授权状态"?: {
  "listing_status"?: "active" | "paused";
  "data_provenance"?: string;
};
  "合约条件"?: {
  "provided"?: boolean;
  "chars"?: number;
  "sha256"?: string;
};
  "获取方式"?: {
  "initial_conditions"?: string;
};
  "published_at"?: string;
};

export type get_api_v1_market_admin_public_listings_listing_id_Response = {
  "listing": MarketPublicListing;
  "nca_watermark"?: string;
  "ts"?: string;
  "data_nature"?: string;
};

export type post_api_site_error_reports_Response = {
  "received": boolean;
  "count": number;
};

export type post_api_v1_clue_pool_Response = {
  "received": boolean;
  "clue_id": string;
  "status": "未认定";
  "note": string;
  "nca_watermark"?: string;
  "ts"?: string;
  "data_nature"?: string;
};

export type get_api_v1_delegation_entry_Response = {
  "outcome": "ok";
  "declarations": DeclarationList;
  "scope_text": string;
  "has_active_delegation": boolean;
  "rule_pack": RulePackSummary;
};

export type post_api_v1_delegation_owner_cards_Response = CardReceipt;

export type get_api_v1_delegation_owner_cards_Response = {
  "outcome": "ok";
  "declarations": DeclarationList;
  "cards": Array<OwnerCardSummary>;
};

export type get_api_v1_delegation_owner_cards_card_id_Response = {
  "outcome": "ok";
  "declarations": DeclarationList;
  "card_id": string;
  "versions": Array<OwnerCardVersion>;
};

export type post_api_v1_delegation_owner_cards_card_id_amend_Response = CardReceipt;

export type post_api_v1_delegation_grant_Response = {
  "outcome": "ok";
  "declarations": DeclarationList;
  "event": "grant";
  "scope_text": string;
  "term_start": (string) | null;
  "term_end": (string) | null;
  "term_text": string;
  "at": string;
};

export type post_api_v1_delegation_revoke_Response = {
  "outcome": "ok";
  "declarations": DeclarationList;
  "event": "revoke";
  "revoked_at": string;
  "immediate": boolean;
  "no_longer_delegate": boolean;
};

export type get_api_v1_delegation_state_Response = {
  "outcome": "ok";
  "declarations": DeclarationList;
  "has_active_delegation": boolean;
  "delegation": DelegationTerm | null;
  "cards": Array<OwnerCardSummary>;
  "history": Array<DelegationEvent>;
};

export type post_api_v1_delegation_verdict_Response = {
  "outcome": "ok";
  "declarations": DeclarationList;
  "class": "ALLOWED" | "REFUSED" | "NO_RULE" | "EXPIRED" | "REVOKED";
  "verdict": string;
  "gap"?: string;
  "card_id"?: string;
  "card_version"?: number;
  "rule_pack_version"?: string;
  "no_longer_delegate"?: boolean;
  "basis"?: Array<VerdictBasis>;
  "last_event"?: {
  "event"?: string;
  "at"?: string;
};
};
