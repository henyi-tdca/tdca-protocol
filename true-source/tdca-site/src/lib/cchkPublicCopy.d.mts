export interface CchkSemanticItem {
  key: string
  title: string
  detail: string
  next_step: string
}

export interface CchkLabeledValue {
  value: string
  label: string
  meaning: string
}

export declare const CCHK_DISCLAIMER: string
export declare const CCHK_NOT_VERDICT: string
export declare const CCHK_FORMAL_FACE_NOTE: string
export declare const CCHK_RATE_LIMIT_TEXT: string
export declare const CCHK_AUTH_NOTES: string[]
export declare const CCHK_SEMANTICS: CchkSemanticItem[]
export declare const CCHK_STATES: CchkLabeledValue[]
export declare const CCHK_ON_FAIL: CchkLabeledValue[]
export declare const CCHK_VERIFY_NOTES: string[]
export declare const CCHK_AS_OF_NOTE: string
export declare const CCHK_TRACEABILITY_NOTE: string
export declare const CCHK_HASH_STEPS: string[]
export declare const CCHK_RINGS: string[]
