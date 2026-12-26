# USAP2-001 P0-3：由 public/openapi.json 自动生成；⛔ 手改。
from typing import Any, NotRequired, TypedDict


ValidationError = TypedDict("ValidationError", {
    "loc": "list[str | int]",
    "msg": "str",
    "type": "str",
})

ErrorResponse = dict[str, Any] | dict[str, Any]

DeclarationList = list[str]

RulePackSummary = TypedDict("RulePackSummary", {
    "pack": "str",
    "version": "str",
    "rule_count": "int",
})

OwnerCardSummary = TypedDict("OwnerCardSummary", {
    "card_id": "str",
    "latest_version": "int",
    "version_count": "int",
})

TimeWindow = TypedDict("TimeWindow", {
    "start": "NotRequired[(str) | None]",
    "end": "NotRequired[(str) | None]",
})

PublicFlags = TypedDict("PublicFlags", {
    "have": "NotRequired[bool]",
    "bounds": "NotRequired[bool]",
    "wish": "NotRequired[bool]",
})

HaveDomain = TypedDict("HaveDomain", {
    "items": "NotRequired[list[str]]",
    "domain": "NotRequired[(str) | None]",
})

BoundsDomain = TypedDict("BoundsDomain", {
    "region": "NotRequired[(str) | None]",
    "time_window": "NotRequired[TimeWindow | None]",
    "amount_cap": "NotRequired[(float) | None]",
    "non_transferables": "NotRequired[list[str]]",
})

WishDomain = TypedDict("WishDomain", {
    "consideration": "NotRequired[(list[str]) | None]",
    "accepts_mediation": "NotRequired[(bool) | None]",
    "public_flags": "NotRequired[PublicFlags | None]",
})

OwnerCardInput = TypedDict("OwnerCardInput", {
    "have": "NotRequired[HaveDomain | None]",
    "bounds": "NotRequired[BoundsDomain | None]",
    "wish": "NotRequired[WishDomain | None]",
})

OwnerCardVersion = TypedDict("OwnerCardVersion", {
    "version": "int",
    "have": "HaveDomain | None",
    "bounds": "BoundsDomain | None",
    "wish": "WishDomain | None",
    "public_flags": "PublicFlags",
    "created_at": "str",
})

CardReceipt = TypedDict("CardReceipt", {
    "outcome": "str",
    "declarations": "DeclarationList",
    "card_id": "str",
    "version": "int",
    "created_at": "str",
    "append_only": "bool",
})

DelegationTerm = TypedDict("DelegationTerm", {
    "term_start": "(str) | None",
    "term_end": "(str) | None",
    "term_text": "str",
    "scope_text": "str",
})

DelegationEvent = TypedDict("DelegationEvent", {
    "event": "str",
    "at": "str",
})

VerdictBasis = TypedDict("VerdictBasis", {
    "rule_id": "str",
    "title": "str",
    "quote": "str",
    "source": "str",
    "rule_pack_version": "str",
})

GrantInput = TypedDict("GrantInput", {
    "term_start": "NotRequired[(str) | None]",
    "term_end": "NotRequired[(str) | None]",
})

VerdictInput = TypedDict("VerdictInput", {
    "card_id": "str",
    "intent_text": "NotRequired[str]",
    "intent": "NotRequired[str]",
})

PublicTextPostInput = TypedDict("PublicTextPostInput", {
    "body": "str",
    "page": "NotRequired[(str) | None]",
})

CluePoolInput = TypedDict("CluePoolInput", {
    "body": "str",
    "page": "NotRequired[(str) | None]",
})

EmptyObject = dict[str, Any]

get_api_public_cchk_rules_Response = TypedDict("get_api_public_cchk_rules_Response", {
    "pack": "NotRequired[str]",
    "rule_pack_version": "NotRequired[str]",
    "pack_status": "NotRequired[str]",
    "rule_count": "NotRequired[int]",
    "digest": "NotRequired[str]",
    "source": "NotRequired[dict[str, Any]]",
    "disclaimer": "NotRequired[str]",
    "check_not_verdict": "NotRequired[str]",
    "formal_face_note": "NotRequired[str]",
    "rate_limit": "NotRequired[dict[str, Any]]",
    "online_check": "NotRequired[bool]",
    "auth": "NotRequired[str]",
    "endpoint_paths": "NotRequired[list[str]]",
    "rules": "NotRequired[list[dict[str, Any]]]",
    "permission": "NotRequired[str]",
    "data_source": "NotRequired[str]",
    "schema_version": "NotRequired[str]",
})

get_api_public_docs_family_Response = TypedDict("get_api_public_docs_family_Response", {
    "family": "NotRequired[str]",
    "count": "NotRequired[int]",
    "source": "NotRequired[str]",
    "principle": "NotRequired[str]",
    "documents": "NotRequired[list[dict[str, Any]]]",
    "permission": "NotRequired[str]",
    "data_source": "NotRequired[str]",
    "schema_version": "NotRequired[str]",
})

get_api_public_docs_family_slug_Response = TypedDict("get_api_public_docs_family_slug_Response", {
    "family": "NotRequired[str]",
    "slug": "NotRequired[str]",
    "filename": "NotRequired[str]",
    "display_name": "NotRequired[str]",
    "version": "NotRequired[str]",
    "bytes": "NotRequired[int]",
    "sha256": "NotRequired[str]",
    "sha256_16": "NotRequired[str]",
    "effective_status": "NotRequired[str]",
    "effective_source": "NotRequired[str]",
    "repo_commit": "NotRequired[str]",
    "content": "NotRequired[str]",
})

get_api_public_docs_regulation_E4_B8_9A_E5_8A_A1_E7_AB_AF_E8_8A_82_E7_82_B9_E6_8E_A5_E5_85_A5_E4_B8_8E_E5_90_8C_E6_9E_84_E5_A5_91_E7_BA_A6_E6_9D_A1_E4_BE_8B_EF_BC_88_E6_9C_BA_E8_AF_BB_E7_89_88_C2_B7_E5_AF_B9_E5_A4_96_E5_85_AC_E5_BC_80_E7_89_88_C2_B7V1_0_EF_BC_89_Response = TypedDict("get_api_public_docs_regulation_E4_B8_9A_E5_8A_A1_E7_AB_AF_E8_8A_82_E7_82_B9_E6_8E_A5_E5_85_A5_E4_B8_8E_E5_90_8C_E6_9E_84_E5_A5_91_E7_BA_A6_E6_9D_A1_E4_BE_8B_EF_BC_88_E6_9C_BA_E8_AF_BB_E7_89_88_C2_B7_E5_AF_B9_E5_A4_96_E5_85_AC_E5_BC_80_E7_89_88_C2_B7V1_0_EF_BC_89_Response", {
    "family": "NotRequired[str]",
    "slug": "NotRequired[str]",
    "filename": "NotRequired[str]",
    "display_name": "NotRequired[str]",
    "version": "NotRequired[str]",
    "bytes": "NotRequired[int]",
    "sha256": "NotRequired[str]",
    "sha256_16": "NotRequired[str]",
    "effective_status": "NotRequired[str]",
    "effective_source": "NotRequired[str]",
    "repo_commit": "NotRequired[str]",
    "content": "NotRequired[str]",
    "permission": "NotRequired[str]",
    "data_source": "NotRequired[str]",
    "schema_version": "NotRequired[str]",
})

get_api_public_registrations_Response = TypedDict("get_api_public_registrations_Response", {
    "face": "NotRequired[str]",
    "count": "NotRequired[int]",
    "items": "NotRequired[list[dict[str, Any]]]",
    "labels": "NotRequired[list[str]]",
    "proof_boundary": "NotRequired[dict[str, Any]]",
    "permission": "NotRequired[str]",
    "data_source": "NotRequired[str]",
    "schema_version": "NotRequired[str]",
})

get_api_public_registrations_record_id_Response = TypedDict("get_api_public_registrations_record_id_Response", {
    "face": "NotRequired[str]",
    "family": "NotRequired[str]",
    "fields": "NotRequired[dict[str, Any]]",
    "note_section": "NotRequired[str]",
    "record_meta": "NotRequired[dict[str, Any]]",
    "labels": "NotRequired[list[str]]",
    "proof_boundary": "NotRequired[dict[str, Any]]",
})

get_api_site_error_reports_count_Response = TypedDict("get_api_site_error_reports_count_Response", {
    "count": "NotRequired[int]",
    "data_nature": "NotRequired[str]",
    "permission": "NotRequired[str]",
    "data_source": "NotRequired[str]",
    "schema_version": "NotRequired[str]",
})

get_api_v1_acceptance_verdicts_Response = TypedDict("get_api_v1_acceptance_verdicts_Response", {
    "data": "NotRequired[dict[str, Any]]",
    "nca_watermark": "NotRequired[str]",
    "ts": "NotRequired[str]",
    "data_nature": "NotRequired[str]",
    "permission": "NotRequired[str]",
    "data_source": "NotRequired[str]",
    "schema_version": "NotRequired[str]",
})

get_api_v1_announcements_list_Response = TypedDict("get_api_v1_announcements_list_Response", {
    "data": "NotRequired[dict[str, Any]]",
    "nca_watermark": "NotRequired[str]",
    "ts": "NotRequired[str]",
    "data_nature": "NotRequired[str]",
    "permission": "NotRequired[str]",
    "data_source": "NotRequired[str]",
    "schema_version": "NotRequired[str]",
})

get_api_v1_assets_five_orders_Response = TypedDict("get_api_v1_assets_five_orders_Response", {
    "data": "NotRequired[dict[str, Any]]",
    "nca_watermark": "NotRequired[str]",
    "ts": "NotRequired[str]",
    "data_nature": "NotRequired[str]",
    "permission": "NotRequired[str]",
    "data_source": "NotRequired[str]",
    "schema_version": "NotRequired[str]",
})

get_api_v1_attestation_history_Response = TypedDict("get_api_v1_attestation_history_Response", {
    "data": "NotRequired[dict[str, Any]]",
    "nca_watermark": "NotRequired[str]",
    "ts": "NotRequired[str]",
    "data_nature": "NotRequired[str]",
    "permission": "NotRequired[str]",
    "data_source": "NotRequired[str]",
    "schema_version": "NotRequired[str]",
})

get_api_v1_attestation_queue_Response = TypedDict("get_api_v1_attestation_queue_Response", {
    "data": "NotRequired[dict[str, Any]]",
    "nca_watermark": "NotRequired[str]",
    "ts": "NotRequired[str]",
    "data_nature": "NotRequired[str]",
    "permission": "NotRequired[str]",
    "data_source": "NotRequired[str]",
    "schema_version": "NotRequired[str]",
})

get_api_v1_audit_chain_public_Response = TypedDict("get_api_v1_audit_chain_public_Response", {
    "data": "NotRequired[dict[str, Any]]",
    "nca_watermark": "NotRequired[str]",
    "ts": "NotRequired[str]",
    "data_nature": "NotRequired[str]",
    "permission": "NotRequired[str]",
    "data_source": "NotRequired[str]",
    "schema_version": "NotRequired[str]",
})

get_api_v1_audit_ledger_public_Response = TypedDict("get_api_v1_audit_ledger_public_Response", {
    "data": "NotRequired[dict[str, Any]]",
    "nca_watermark": "NotRequired[str]",
    "ts": "NotRequired[str]",
    "data_nature": "NotRequired[str]",
    "permission": "NotRequired[str]",
    "data_source": "NotRequired[str]",
    "schema_version": "NotRequired[str]",
})

get_api_v1_audit_nca_nca_id_Response = TypedDict("get_api_v1_audit_nca_nca_id_Response", {
    "data": "NotRequired[dict[str, Any]]",
    "nca_watermark": "NotRequired[str]",
})

get_api_v1_audit_nca_nca_id_recalc_Response = TypedDict("get_api_v1_audit_nca_nca_id_recalc_Response", {
    "data": "NotRequired[dict[str, Any]]",
    "nca_watermark": "NotRequired[str]",
    "ts": "NotRequired[str]",
    "data_nature": "NotRequired[str]",
})

get_api_v1_clue_pool_count_Response = TypedDict("get_api_v1_clue_pool_count_Response", {
    "by_status": "NotRequired[dict[str, Any]]",
    "total": "NotRequired[int]",
    "note": "NotRequired[str]",
    "permission": "NotRequired[str]",
    "data_source": "NotRequired[str]",
    "schema_version": "NotRequired[str]",
})

get_api_v1_dual_channel_Response = list[dict[str, Any]]

get_api_v1_formal_conclusion_catalog_Response = TypedDict("get_api_v1_formal_conclusion_catalog_Response", {
    "data": "NotRequired[dict[str, Any]]",
    "nca_watermark": "NotRequired[str]",
    "ts": "NotRequired[str]",
    "data_nature": "NotRequired[str]",
    "permission": "NotRequired[str]",
    "data_source": "NotRequired[str]",
    "schema_version": "NotRequired[str]",
})

get_api_v1_governance_baseline_Response = TypedDict("get_api_v1_governance_baseline_Response", {
    "data": "NotRequired[dict[str, Any]]",
    "nca_watermark": "NotRequired[str]",
    "ts": "NotRequired[str]",
    "data_nature": "NotRequired[str]",
    "permission": "NotRequired[str]",
    "data_source": "NotRequired[str]",
    "schema_version": "NotRequired[str]",
})

get_api_v1_health_Response = TypedDict("get_api_v1_health_Response", {
    "status": "NotRequired[str]",
    "time": "NotRequired[str]",
    "version": "NotRequired[str]",
    "deps": "NotRequired[dict[str, Any]]",
    "permission": "NotRequired[str]",
    "data_source": "NotRequired[str]",
    "schema_version": "NotRequired[str]",
})

get_api_v1_knowledge_terms_Response = TypedDict("get_api_v1_knowledge_terms_Response", {
    "data": "NotRequired[dict[str, Any]]",
    "nca_watermark": "NotRequired[str]",
    "ts": "NotRequired[str]",
    "data_nature": "NotRequired[str]",
    "permission": "NotRequired[str]",
    "data_source": "NotRequired[str]",
    "schema_version": "NotRequired[str]",
})

get_api_v1_library_family_Response = TypedDict("get_api_v1_library_family_Response", {
    "data": "NotRequired[dict[str, Any]]",
    "nca_watermark": "NotRequired[str]",
    "ts": "NotRequired[str]",
    "data_nature": "NotRequired[str]",
    "permission": "NotRequired[str]",
    "data_source": "NotRequired[str]",
    "schema_version": "NotRequired[str]",
})

get_api_v1_library_family_slug_Response = TypedDict("get_api_v1_library_family_slug_Response", {
    "data": "NotRequired[dict[str, Any]]",
    "nca_watermark": "NotRequired[str]",
    "ts": "NotRequired[str]",
    "data_nature": "NotRequired[str]",
    "permission": "NotRequired[str]",
    "data_source": "NotRequired[str]",
    "schema_version": "NotRequired[str]",
})

get_api_v1_library_families_Response = TypedDict("get_api_v1_library_families_Response", {
    "data": "NotRequired[dict[str, Any]]",
    "nca_watermark": "NotRequired[str]",
    "ts": "NotRequired[str]",
    "data_nature": "NotRequired[str]",
    "permission": "NotRequired[str]",
    "data_source": "NotRequired[str]",
    "schema_version": "NotRequired[str]",
})

get_api_v1_market_admin_public_listings_Response = TypedDict("get_api_v1_market_admin_public_listings_Response", {
    "data": "NotRequired[dict[str, Any]]",
    "nca_watermark": "NotRequired[str]",
    "ts": "NotRequired[str]",
    "data_nature": "NotRequired[str]",
    "permission": "NotRequired[str]",
    "data_source": "NotRequired[str]",
    "schema_version": "NotRequired[str]",
})

get_api_v1_market_sim_chains_Response = TypedDict("get_api_v1_market_sim_chains_Response", {
    "data": "NotRequired[dict[str, Any]]",
    "nca_watermark": "NotRequired[str]",
    "ts": "NotRequired[str]",
    "data_nature": "NotRequired[str]",
    "permission": "NotRequired[str]",
    "data_source": "NotRequired[str]",
    "schema_version": "NotRequired[str]",
})

get_api_v1_notifier_mrcr_status_Response = TypedDict("get_api_v1_notifier_mrcr_status_Response", {
    "data": "NotRequired[dict[str, Any]]",
    "nca_watermark": "NotRequired[str]",
    "ts": "NotRequired[str]",
    "data_nature": "NotRequired[str]",
    "permission": "NotRequired[str]",
    "data_source": "NotRequired[str]",
    "schema_version": "NotRequired[str]",
})

get_api_v1_regulations_index_Response = TypedDict("get_api_v1_regulations_index_Response", {
    "data": "NotRequired[dict[str, Any]]",
    "nca_watermark": "NotRequired[str]",
    "ts": "NotRequired[str]",
    "data_nature": "NotRequired[str]",
    "permission": "NotRequired[str]",
    "data_source": "NotRequired[str]",
    "schema_version": "NotRequired[str]",
})

get_api_v1_sandbox_sea_status_Response = TypedDict("get_api_v1_sandbox_sea_status_Response", {
    "data": "NotRequired[dict[str, Any]]",
    "nca_watermark": "NotRequired[str]",
    "ts": "NotRequired[str]",
    "data_nature": "NotRequired[str]",
    "permission": "NotRequired[str]",
    "data_source": "NotRequired[str]",
    "schema_version": "NotRequired[str]",
})

get_api_v1_three_state_negative_space_Response = TypedDict("get_api_v1_three_state_negative_space_Response", {
    "version": "NotRequired[str]",
    "purpose": "NotRequired[str]",
    "wording_note": "NotRequired[str]",
    "categories": "NotRequired[list[str]]",
    "operators": "NotRequired[list[dict[str, Any]]]",
    "cells": "NotRequired[list[dict[str, Any]]]",
    "human_judged": "NotRequired[dict[str, Any]]",
    "permission": "NotRequired[str]",
    "data_source": "NotRequired[str]",
    "schema_version": "NotRequired[str]",
})

get_api_v1_three_state_sandbox_Response = TypedDict("get_api_v1_three_state_sandbox_Response", {
    "version": "NotRequired[str]",
    "purpose": "NotRequired[str]",
    "feasible_domain": "NotRequired[dict[str, Any]]",
    "dimensions": "NotRequired[list[dict[str, Any]]]",
    "permission": "NotRequired[str]",
    "data_source": "NotRequired[str]",
    "schema_version": "NotRequired[str]",
})

get_api_public_registrations_record_id_evidence_Response = TypedDict("get_api_public_registrations_record_id_evidence_Response", {
    "用途声明": "str",
    "栏一_件名与路径": "dict[str, Any]",
    "栏二_内容哈希与字节": "dict[str, Any]",
    "栏三_登记时间戳与记录号": "dict[str, Any]",
    "栏四_链段": "dict[str, Any]",
})

MarketPublicListing = TypedDict("MarketPublicListing", {
    "listing_id": "NotRequired[str]",
    "权属信息": "NotRequired[dict[str, Any]]",
    "资产类型": "NotRequired[dict[str, Any]]",
    "授权信息": "NotRequired[dict[str, Any]]",
    "授权状态": "NotRequired[dict[str, Any]]",
    "合约条件": "NotRequired[dict[str, Any]]",
    "获取方式": "NotRequired[dict[str, Any]]",
    "published_at": "NotRequired[str]",
})

get_api_v1_market_admin_public_listings_listing_id_Response = TypedDict("get_api_v1_market_admin_public_listings_listing_id_Response", {
    "listing": "MarketPublicListing",
    "nca_watermark": "NotRequired[str]",
    "ts": "NotRequired[str]",
    "data_nature": "NotRequired[str]",
})

post_api_site_error_reports_Response = TypedDict("post_api_site_error_reports_Response", {
    "received": "bool",
    "count": "int",
})

post_api_v1_clue_pool_Response = TypedDict("post_api_v1_clue_pool_Response", {
    "received": "bool",
    "clue_id": "str",
    "status": "str",
    "note": "str",
    "nca_watermark": "NotRequired[str]",
    "ts": "NotRequired[str]",
    "data_nature": "NotRequired[str]",
})

get_api_v1_delegation_entry_Response = TypedDict("get_api_v1_delegation_entry_Response", {
    "outcome": "str",
    "declarations": "DeclarationList",
    "scope_text": "str",
    "has_active_delegation": "bool",
    "rule_pack": "RulePackSummary",
})

post_api_v1_delegation_owner_cards_Response = CardReceipt

get_api_v1_delegation_owner_cards_Response = TypedDict("get_api_v1_delegation_owner_cards_Response", {
    "outcome": "str",
    "declarations": "DeclarationList",
    "cards": "list[OwnerCardSummary]",
})

get_api_v1_delegation_owner_cards_card_id_Response = TypedDict("get_api_v1_delegation_owner_cards_card_id_Response", {
    "outcome": "str",
    "declarations": "DeclarationList",
    "card_id": "str",
    "versions": "list[OwnerCardVersion]",
})

post_api_v1_delegation_owner_cards_card_id_amend_Response = CardReceipt

post_api_v1_delegation_grant_Response = TypedDict("post_api_v1_delegation_grant_Response", {
    "outcome": "str",
    "declarations": "DeclarationList",
    "event": "str",
    "scope_text": "str",
    "term_start": "(str) | None",
    "term_end": "(str) | None",
    "term_text": "str",
    "at": "str",
})

post_api_v1_delegation_revoke_Response = TypedDict("post_api_v1_delegation_revoke_Response", {
    "outcome": "str",
    "declarations": "DeclarationList",
    "event": "str",
    "revoked_at": "str",
    "immediate": "bool",
    "no_longer_delegate": "bool",
})

get_api_v1_delegation_state_Response = TypedDict("get_api_v1_delegation_state_Response", {
    "outcome": "str",
    "declarations": "DeclarationList",
    "has_active_delegation": "bool",
    "delegation": "DelegationTerm | None",
    "cards": "list[OwnerCardSummary]",
    "history": "list[DelegationEvent]",
})

post_api_v1_delegation_verdict_Response = TypedDict("post_api_v1_delegation_verdict_Response", {
    "outcome": "str",
    "declarations": "DeclarationList",
    "class": "str",
    "verdict": "str",
    "gap": "NotRequired[str]",
    "card_id": "NotRequired[str]",
    "card_version": "NotRequired[int]",
    "rule_pack_version": "NotRequired[str]",
    "no_longer_delegate": "NotRequired[bool]",
    "basis": "NotRequired[list[VerdictBasis]]",
    "last_event": "NotRequired[dict[str, Any]]",
})
