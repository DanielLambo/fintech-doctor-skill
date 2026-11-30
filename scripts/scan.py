#!/usr/bin/env python3
"""Fintech Doctor by Blaze: first-pass scanner.

A metal detector, not a verdict: it lists *candidate* evidence (file:line) and
whether common mitigations appear anywhere in the repo. Every hit has to be read
in context before it becomes a finding. Read-only, stdlib only, no network access, no telemetry.

Usage:
    python3 scan.py [repo_root] [--max-hits N] [--json]
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import stat
from pathlib import Path

SKIP_DIRS = {
    ".git", "node_modules", ".next", "dist", "build", "out", ".turbo", ".vercel",
    "coverage", "vendor", ".venv", "venv", "env", "__pycache__", ".pytest_cache",
    ".mypy_cache", "Pods", "DerivedData", ".gradle", "target", ".expo",
    ".svelte-kit", ".nuxt", ".cache", ".idea", ".vscode", "storybook-static",
}
SKIP_FILES = {
    "package-lock.json", "yarn.lock", "pnpm-lock.yaml", "bun.lockb", "poetry.lock",
    "Cargo.lock", "Gemfile.lock", "composer.lock", "go.sum", "uv.lock",
}
CODE = {".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs", ".py", ".rb", ".go", ".java",
        ".kt", ".swift", ".rs", ".php", ".cs", ".dart", ".vue", ".svelte", ".astro",
        ".graphql", ".gql", ".sh"}
SCHEMA = {".prisma", ".sql"}
UI = {".jsx", ".tsx", ".html", ".htm", ".vue", ".svelte", ".astro", ".md", ".mdx",
      ".json", ".txt", ".liquid", ".hbs", ".ejs"}
CONFIG = {".json", ".yaml", ".yml", ".toml"}
ALL = CODE | SCHEMA | UI | CONFIG
MAX_BYTES = 800_000
I = re.IGNORECASE


def _version() -> str:
    """The one version, from the VERSION file at the repo root."""
    try:
        return (Path(__file__).resolve().parent.parent / "VERSION").read_text(encoding="utf-8").strip() or "0.0.0"
    except OSError:
        return "0.0.0"
VERSION = _version()
# Route/file paths that are risk candidates on their own (reported once, at line 1).
PATH_RISKS = {
    "FD-09": re.compile(r"transfer|withdraw|payout|send-?money|remit|p2p", I),
    "FD-18": re.compile(r"webhook", I),
}

# --------------------------------------------------------------------------
# Signals: what kind of patient is this? (counted, not reported as findings)
# --------------------------------------------------------------------------
SIGNALS = [
    ("money movement", r"outgoing.?payment|incoming.?payment|send.?money|\bp2p\b|remittan|withdraw|payout|createTransfer|transfer(Funds|Money)|@interledger|rafiki|open.?payments|walletAddress|wallet_address", CODE | SCHEMA),
    ("stored balances", r"\bbalance\b", CODE | SCHEMA),
    ("cards", r"stripe|card.?number|braintree|adyen|checkout\.com|square", CODE),
    ("bank data", r"plaid|mx\.com|finicity|teller\.io|routing.?number|account.?number", CODE | SCHEMA),
    ("lending/credit", r"cash.?advance|\bbnpl\b|earned.?wage|\bapr\b|\bloan\b|credit.?(score|report|line)", CODE | UI),
    ("investing/crypto", r"\bapy\b|brokerage|drivewealth|alpaca|portfolio|staking|crypto|ethers|web3|solana|bitcoin|usdc", CODE | UI),
    ("PII (gov IDs)", r"\bssn\b|social.?security|passport|drivers?.?licen[sc]e|tax.?id|date.?of.?birth|\bdob\b", CODE | SCHEMA),
    ("health data", r"\bpatient|diagnos\w*|medical|prescription|medication|icd-?10|\behr\b|\bemr\b|fhir|hl7|health.?record|symptom|therap(y|ist)|mental.?health|\bhipaa\b|\bphi\b|lab.?result", ALL),
    ("LLM usage", r"openai|@anthropic-ai|\banthropic\b|@ai-sdk|from ['\"]ai['\"]|langchain|llamaindex|chat\.completions|generateText|streamText|gemini|groq", CODE),
    ("email sending", r"\bresend\b|sendgrid|postmark|mailgun|nodemailer|SendEmailCommand|@react-email|mailchimp|loops\.so|customerio|brevo", CODE),
    ("SMS sending", r"twilio|vonage|plivo|messagebird|sinch|sendSms|send_sms|PublishCommand", CODE),
    ("subscriptions", r"subscription|auto.?renew|recurring|free.?trial", CODE | UI),
    ("business customers", r"business_type['\"]?\s*[:=]\s*['\"]company|employer.?identification|\bein\b|legal.?entity|company_?name|businessName|\bkyb\b", CODE | SCHEMA | UI),
    ("EU users", r"\bgdpr\b|\bpsd2\b|\biban\b|\bsepa\b|currency:\s*['\"]eur['\"]|['\"]EUR['\"]|\bmica\b|de-DE|fr-FR|es-ES|it-IT|nl-NL", CODE | UI),
    ("auth", r"next-auth|@auth/|clerk|supabase\.auth|firebase/auth|lucia|passport\b|jsonwebtoken|bcrypt|argon2", CODE),
]

# --------------------------------------------------------------------------
# Risk candidates: places to go read. (id, label, regex, extensions, flags)
# --------------------------------------------------------------------------
SECRET_RE = (r"sk_live_[0-9A-Za-z]{8,}|rk_live_[0-9A-Za-z]{8,}|AKIA[0-9A-Z]{16}"
             r"|-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----|ghp_[A-Za-z0-9]{30,}"
             r"|xox[baprs]-[A-Za-z0-9-]{10,}|sk-ant-[A-Za-z0-9_-]{20,}|sk-(?:proj-)?[A-Za-z0-9_-]{32,}"
             r"|AIza[0-9A-Za-z_-]{35}|eyJhbGciOi[A-Za-z0-9_-]{20,}\.[A-Za-z0-9_-]{20,}"
             r"|(?:NEXT_PUBLIC|VITE|EXPO_PUBLIC|REACT_APP)_[A-Z0-9_]*(?:SECRET|SERVICE_ROLE|PRIVATE|SK_)[A-Z0-9_]*")

RISKS = [
    ("FD-09", "money movement / custody — who holds the funds?", r"outgoing.?payment|send.?money|\bp2p\b|remittan|withdraw|payout|createTransfer|transfer(Funds|Money)|@interledger|rafiki|open.?payments", CODE, I),
    ("FD-11", "possible SAR tipping-off copy", r"suspicious activity|flagged (for|as) (fraud|suspicious|review|aml)|reported (you|your account|this account) to|under (an? )?(aml|fraud|compliance) (review|investigation)|money laundering|reported to (fincen|the authorities|law enforcement)", UI | CODE, I),
    ("FD-10", "FDIC / 'bank' claims", r"\bfdic\b|federally insured|your (new )?bank\b|(we are|we're) a bank|banking (app|platform|services)|\bneobank\b|online bank|deposits are insured", UI | CODE, I),
    ("FD-01", "mutable balance writes", r"\bbalance\s*(\+=|-=)|set\s+balance\s*=|balance\s*:\s*\{\s*(increment|decrement)|\.(update|upsert)\([^)]*balance|balance\s*=\s*balance\s*[-+]", CODE | SCHEMA, I),
    ("FD-16", "floating-point money",
     r"(parseFloat|Number)\s*\([^)]*(amount|balance|price|total|fee|usd|cents)"
     # Go, Prisma, Kotlin, Swift: `Balance float64`, `balance Float`
     r"|(?i:\b(amount|balance|price|total|fee)\w*\s+(float|double|real)\d*\b)"
     # Java, C#, C: `double amount`
     r"|(?i:\b(float|double)\d*\s+(amount|balance|price|total|fee)\w*\b)"
     r"|\b(amount|balance|price|total|fee)\w*\s*:\s*(float|double)\b"
     r"|\.toFixed\(2\)|Math\.round\([^)]*\*\s*100\s*\)", CODE | SCHEMA, 0),
    ("FD-18", "webhook handlers — verify signatures", r"webhook", CODE, I),
    ("FD-25", "credit / consumer-report data", r"credit.?(report|score|pull|check|bureau)|experian|equifax|transunion|soft.?pull|hard.?pull|underwrit|creditworth", CODE | UI, I),
    ("FD-15", "lending / cash advance / BNPL / EWA", r"cash.?advance|buy now,? pay later|\bbnpl\b|earned.?wage|\bewa\b|\bapr\b|line of credit|installment", UI | CODE, I),
    ("FD-28", "yield / investment claims", r"\bapy\b|guaranteed (return|yield|profit)|earn(s|ing)? (up to )?\d+(\.\d+)?\s?%|passive income|staking rewards|robo.?advis|we recommend (buying|investing)", UI, I),
    ("FD-19", "raw card data handling", r"card.?number|cardnumber|card_number|\bcvv\b|\bcvc\b|security.?code|\bpan\b", CODE | SCHEMA, I),
    ("FD-33", "pressure / dark-pattern copy", r"only \d+ (left|spots|remaining)|offer ends|limited.?time|hurry|expires in|countdown|act now|last chance", UI, I),
    ("FD-34", "record loaded by request id — check ownership scoping", r"params\.(id|accountId|userId|walletId|transactionId)\b|req\.params\.\w+|searchParams\.get\(\s*['\"](id|userId|accountId|walletId)['\"]|request\.args\.get\(\s*['\"](id|user_id|account_id)", CODE, 0),
    ("FD-34", "Supabase service_role / RLS / permissive rules", r"service_?role|disable row level security|using\s*\(\s*true\s*\)|allow read, write: if true", CODE | SCHEMA | CONFIG, I),
    ("FD-35", "hardcoded / exposed secrets", SECRET_RE, ALL | {".env"}, 0),
    ("FD-36", "trusting client-sent privileged fields", r"(req\.body|body|await req\.json\(\)|request\.json)\s*(\.|\[['\"])\s*(role|isAdmin|is_admin|price|balance|userId|user_id|plan|tier)\b", CODE, 0),
    ("FD-20", "sensitive PII columns — encrypted at rest?", r"\b(ssn|social_?security\w*|tax_?id|passport\w*|drivers?_?licen[sc]e\w*|account_?number|routing_?number|date_?of_?birth|dob|plaid_?access_?token|access_?token)\b", SCHEMA, I),
    ("FD-20", "logging sensitive data", r"(console\.(log|info|debug|warn|error)|logger\.\w+|\bprint|logging\.\w+)\s*\([^\n]*(password|passwd|\bssn\b|social.?security|\bcvv\b|\bcvc\b|card.?number|secret|token|routing|account.?number|\bdob\b|diagnos|req\.body|request\.body)", CODE, I),
    ("FD-42", "third-party CDN / fonts (EU IP leak)", r"fonts\.googleapis\.com|fonts\.gstatic\.com|cdn\.jsdelivr\.net|unpkg\.com|cdnjs\.cloudflare\.com|use\.typekit\.net|kit\.fontawesome\.com", UI | CODE, I),
    ("FD-43", "session replay / recording", r"hotjar|fullstory|logrocket|mouseflow|smartlook|clarity\.ms|@microsoft/clarity|\brrweb\b|session.?recording|sessionReplay|replayIntegration|replaysSessionSampleRate|disable_session_recording", CODE | UI, I),
    ("FD-44", "biometrics", r"biometric|face.?id|touch.?id|LocalAuthentication|expo-local-authentication|react-native-biometrics|face-api|rekognition|liveness|selfie|voiceprint|fingerprintjs", CODE, I),
    ("FD-46", "SMS sending — consent + STOP?", r"twilio|vonage|plivo|messagebird|sinch|sendSms|send_sms|PublishCommand", CODE, I),
    ("FD-47", "email sending — unsubscribe?", r"\bresend\b|sendgrid|postmark|mailgun|nodemailer|SendEmailCommand|@react-email|mailchimp|loops\.so|customerio|brevo", CODE, I),
    ("FD-48", "images without alt text", r"<img(?![^>]*\balt=)[^>]*>|<Image(?![^>]*\balt=)[^>\n]*/>", UI, 0),
    ("FD-14", "subscriptions / auto-renew", r"subscriptions?\.create|auto.?renew|recurring|free.?trial|billing.?cycle|mode:\s*['\"]subscription", CODE | UI, I),
    ("FD-03", "objective marketing claims — is there data behind each one?", r"up to \$\s?\d|instant(ly)? (cash|transfer|access|approval|deposit)|\bguaranteed\b|no (hidden )?fees|zero fees|\$0 fees|free (instant|transfers?|cash)|can'?t lose|risk.?free|pre.?approved|approved in (minutes|seconds)", UI, I),
    ("FD-04", "complaint text handled outside a dispute flow?", r"(didn'?t|did not) (make|authori[sz]e) (this|that|the)|unauthori[sz]ed (charge|transaction|payment)|dispute (a|this) (charge|transaction)|report (a )?(problem|fraud)", CODE | UI, I),
    ("FD-08", "compliance restrictions in docs/config — enforced server-side?", r"high.?risk (customers?|users?|business)|prohibited (business|industr|countr|state)|restricted (states?|countries|jurisdictions|business)|program (agreement|restriction)|do not onboard|not permitted to onboard", UI | CONFIG, I),
    ("FD-23", "age / minors handling", r"\bminor(s)?\b|under (13|18|21)|\bteen\b|parental consent|custodial account|cosigner", CODE | UI, I),
    ("FD-59", "rate / APY advertising — stated as APY with conditions?", r"\bapy\b|high.?yield|earn \d+(\.\d+)?\s?%|\d+(\.\d+)?\s?% (interest|apy|apr)", UI, I),
    ("FD-35", "secret-looking names in committed wrangler vars", r"^\s*[A-Z0-9_]*(SECRET|TOKEN|PRIVATE|API_KEY|SK_)[A-Z0-9_]*\s*=\s*[\"']\S+", {".toml"}, 0),
    ("FD-20", "error tracker sending default PII", r"sendDefaultPii\s*:\s*true|send_default_pii\s*=\s*True", CODE, 0),
    ("FD-40", "public S3 / storage ACL", r"public-read|PublicRead|BlockPublicAcls\s*:\s*false|BlockPublicPolicy\s*:\s*false|public:\s*true", CODE | CONFIG, 0),
    ("FD-60", "whole record returned to the client — field allowlist?", r"(res\.(json|send)|Response\.json|NextResponse\.json|jsonify|return)\s*\(\s*(await\s+)?(user|account|customer|profile|applicant|member)s?\s*\)", CODE, 0),
    ("FD-60", "full sensitive value rendered on a page — masked?", r"\{\s*[\w?.]*\.(ssn|socialSecurity\w*|accountNumber|account_number|routingNumber|routing_number|taxId|tax_id|dob|dateOfBirth|date_of_birth)\s*\}", {".jsx", ".tsx", ".vue", ".svelte", ".astro"}, 0),
    ("FD-61", "legacy or hand-rolled payment API", r"stripe\.(charges|tokens|sources)\.create|Stripe::Charge\.create|stripe\.Charge\.create|createToken\(\s*card|cardElement|card_number\s*[:=]", CODE, I),
    ("FD-61", "full-access Stripe secret key (a restricted rk_ key is safer)", r"new Stripe\(\s*process\.env\.[A-Z_]*SECRET[A-Z_]*|stripe\.api_key\s*=\s*os\.(environ|getenv)[^\n]*SECRET|Stripe\(\s*['\"]sk_", CODE, 0),
    ("FD-61", "Checkout session read on the success page (fulfillment belongs in the webhook)", r"checkout\.sessions\.retrieve\(|checkout\.Session\.retrieve\(", UI | CODE, 0),
    ("FD-61", "Stripe automatic_tax on — needs an active tax registration or it collects $0", r"automatic_tax\s*[:=\[]", CODE, 0),
    ("FD-63", "admin money action — check a second person must approve", r"(adjust|override|manual|admin)[_-]?(balance|credit|payout|refund)|(balance|ledger)[_-]?adjust|approve[_-]?(payout|refund|withdrawal)|force[_-]?(payout|refund)", CODE, I),
    ("FD-64", "cascade or hard delete reaching money/KYC records", r"onDelete:\s*Cascade|ON DELETE CASCADE|on_delete=models\.CASCADE|dependent:\s*:destroy|delete(Many)?\(\s*\{?\s*where:[^)]{0,80}(user|account)Id", CODE | SCHEMA, I),
    ("FD-E1", "3-D Secure / SCA turned off or skipped", r"request_three_d_secure['\"]?\s*[:=]\s*['\"]?(none|false)|three_d_secure['\"]?\s*[:=]\s*(false|['\"]none)|sca[_-]?exempt|skip[_-]?(sca|3ds|mfa)", CODE, I),
    ("FD-66", "payout destination / contact change — check step-up auth and a hold", r"(update|change|set|edit)[_-]?(payout|bank|external|withdrawal)[_-]?(account|destination|method|details)|(update|change)[_-]?(email|phone)\b", CODE, I),
    ("FD-22", "audit or ledger rows the app can rewrite", r"(audit|ledger|journal)\w*\.(update|delete|updateMany|deleteMany|upsert)\(|UPDATE\s+\"?(audit|ledger|journal)|DELETE\s+FROM\s+\"?(audit|ledger|journal)", CODE | SCHEMA, I),
    ("FD-62", "product type with state registration rules (CA CCFPL etc.)", r"earned.?wage|income.?based advance|\bewa\b|debt settlement|debt relief|income.?share agreement|\bisa\b.{0,20}(income|education)", CODE | UI, I),
    ("FD-24", "browsewrap terms — agreement without an action?", r"by (using|continuing|visiting|accessing)[^.]{0,60}(you )?agree", UI, I),
    ("FD-H2", "ad / analytics pixels (PHI or CIPA leakage)", r"fbq\(|connect\.facebook\.net|facebook.?pixel|gtag\(|googletagmanager|google-analytics|analytics\.track|mixpanel|amplitude|tiktok.?pixel|snaptr|linkedin.?insight|posthog", CODE | UI, I),
    ("FD-52", "LLM calls — check prompt injection & tool scope", r"openai|@anthropic-ai|@ai-sdk|langchain|llamaindex|chat\.completions|generateText|streamText|tools\s*:\s*\[|tool_choice", CODE, I),
    ("FD-53", "agent / automation with broad permissions", r"dangerously-?skip-?permissions|bypassPermissions|--yolo|auto.?approve|\"Bash\(\*\)\"|claude-code-action", CODE | CONFIG, I),
    ("FD-70", "stablecoin issuance or custody — permitted issuer under the GENIUS Act?", r"stablecoin|\bmint\w*\b.{0,30}(usdc|usdt|pyusd|dollar.?token)", CODE | UI, I),
    ("FD-71", "collections / dunning outreach — frequency caps, quiet hours, cease handling?", r"dunning|debt.?collect|delinquen|past.?due|charge.?off|collection.?(call|sms|text|email|notice|agency)", CODE | UI, I),
    ("FD-72", "auto-debit may be required for a loan (Reg E compulsory use)", r"(required?|must|mandatory)\w*.{0,30}auto.?(pay|debit)|auto.?(pay|debit)\w*.{0,25}(required|mandatory)|enroll\w*.{0,25}auto.?pay|autopay_?required", CODE | UI, I),
]

# Same-file combinations: worth a look only when both halves appear together.
COMBOS = [
    ("FD-21", "customer data near an AI / LLM call — redacted first?",
     r"openai|@anthropic-ai|\banthropic\b|@ai-sdk|generateText|streamText|chat\.completions|messages\.create\(|langchain|gemini",
     r"\bssn\b|social.?security|account.?number|routing.?number|date.?of.?birth|\bdob\b|transactions?\b|\bbalance\b|tax.?id|passport"),
    ("FD-70", "yield or rewards on stablecoin balances — the GENIUS Act bans issuer yield",
     r"stablecoin|\busdc\b|\busdt\b|\bpyusd\b",
     r"\bapy\b|\byield\b|\binterest\b|rewards?\b|earn \d"),
    ("FD-26", "automated credit decision using possible proxy inputs — tested for disparate impact?",
     r"\.predict\(|predict_proba|underwrit|credit.?decision|approve|decline",
     r"zip.?code|postal|\bzip\b|school|cohort.?default|nationality|immigration|citizenship|first.?name|language|device.?type"),
]

# --------------------------------------------------------------------------
# Mitigations: if NONE of these appear anywhere, the matching risk is a strong
# candidate. If they DO appear, check they're actually on the right path.
# --------------------------------------------------------------------------
MITIGATIONS = [
    ("FD-69", "servicemember checks (MLA/SCRA)", r"\bmla\b|\bmapr\b|\bscra\b|covered.?borrower|servicemember|military.?lending|\bdmdc\b"),
    ("FD-71", "collection conduct controls (frequency cap, quiet hours, cease)", r"(call|contact).?(cap|limit|frequency)|quiet.?hours|cease.?(contact|communication)|do.?not.?contact|7.?in.?7"),
    ("FD-65", "business owners collected (KYB)", r"beneficial.?owner|owners_provided|ownership_?percent|control.?person|\bkyb\b|middesk|persons\.create"),
    ("FD-66", "limits, velocity or step-up on money moves", r"velocity|daily_?limit|per_?user_?limit|spend(ing)?_?limit|transfer_?limit|step.?up|re.?auth|cooling.?off|payout_?hold|radar"),
    ("FD-67", "consumer statements", r"periodic.?statement|monthly.?statement|account.?statement|generateStatement|statement_?pdf"),
    ("FD-68", "bank-data consent and disconnect", r"item/remove|itemRemove|item_remove|consented_?at|linked.?accounts|disconnect"),
    ("FD-63", "second-person approval on money actions", r"approver_?id|approved_?by|maker.?checker|four.?eyes|dual.?control|requires_?approval|requiresApproval"),
    ("FD-E3", "GDPR records, DPAs or data-request handling", r"record.?of.?processing|\bropa\b|data.?processing.?agreement|\bdsar\b|data.?subject.?(request|access)"),
    ("FD-E8", "EU/UK sanctions and PEP screening", r"\bpep\b|politically.?exposed|eu.?consolidated|eu.?sanctions|\bhmt\b|ofsi"),
    ("FD-64", "retention rules on regulated records", r"retain_?until|retention_?(period|policy|days)|legal_?basis|anonymi[sz]e"),
    ("FD-09", "licensed partner / BaaS / processor holds funds", r"unit\.co|@unit-finance|synctera|treasury.?prime|column\.com|stripe.?treasury|stripe.?connect|connected.?account|accounts\.create\(|modern.?treasury|increase\.com|lithic|marqeta|dwolla|currencycloud|transferwise|wise\.com|bridge\.xyz|circle\.com|sponsor.?bank|\bfbo\b|for benefit of|\bmoov\b|rapyd|galileo|bond\.tech"),
    ("FD-06", "OFAC / sanctions screening", r"\bofac\b|sanction|\bsdn\b|complyadvantage|comply.?advantage|sardine|alloy|middesk|watchlist|world.?check|chainalysis|trm.?labs|elliptic"),
    ("FD-07", "KYC / identity verification", r"\bkyc\b|know.?your.?customer|persona|onfido|jumio|veriff|socure|alloy|stripe.*identity|sumsub|idnow|footprint|identity.?verif"),
    ("FD-04", "dispute / error-resolution flow", r"dispute|error.?resolution|provisional.?credit|unauthori[sz]ed.?transfer|chargeback"),
    ("FD-27", "remittance disclosures / cancellation window", r"remittance.?(disclosure|receipt)|pre.?payment.?disclosure|cancel(lation)?.?window|30.?minute|exchange.?rate.?disclos|fx.?disclos"),
    ("FD-01", "double-entry ledger", r"\bledger|journal.?entr|double.?entry|\bpostings?\b|tigerbeetle|formance|\bblnk\b"),
    ("FD-16", "decimal / integer-cents money", r"decimal\.js|big\.js|bignumber|dinero|Prisma\.Decimal|@db\.Decimal|\bDecimal\b|numeric\(|NUMERIC|BigInt|_cents\b|amount_?in_?cents|amountCents|minor.?units|currency\.js"),
    ("FD-17", "idempotency / row locking", r"idempoten|FOR UPDATE|forUpdate|isolationLevel|serializable|advisory.?lock|optimistic.?lock|\$transaction"),
    ("FD-18", "webhook signature verification", r"constructEvent|verifyWebhook|webhooks?\.verify|svix|x-signature|x-hub-signature|stripe-signature|plaid-verification|createHmac|timingSafeEqual|compare_digest|verify_?signature|http-?signature"),
    ("FD-25", "FCRA adverse action / permissible purpose", r"adverse.?action|permissible.?purpose|reasons? for (denial|decline)"),
    ("FD-29", "dormancy / unclaimed property handling", r"dormant|escheat|unclaimed|abandoned.?property|last.?activity"),
    ("FD-32", "written security program / incident response", r"incident.?response|information.?security.?program|security\.txt|SECURITY\.md|\bwisp\b"),
    ("FD-34", "RLS / ownership scoping", r"enable row level security|create policy|auth\.uid\(\)|userId:\s*(session|user|ctx|auth)|\.eq\(\s*['\"]user_id|owner_?id|assertOwner|authorize\("),
    ("FD-20", "field-level encryption", r"encrypt|pgcrypto|pgsodium|\bkms\b|vault|createCipheriv|aes-?256|fernet|libsodium"),
    ("FD-37", "rate limiting", r"rate.?limit|ratelimit|express-rate-limit|throttl|slowapi|limiter|rack-attack"),
    ("FD-38", "MFA / 2FA", r"\bmfa\b|\btotp\b|two.?factor|\b2fa\b|webauthn|passkey|otplib|speakeasy|multi.?factor"),
    ("FD-39", "backups / disaster recovery", r"backup|\bpitr\b|point.?in.?time|failover|disaster.?recovery"),
    ("FD-23", "age gate / date of birth", r"date.?of.?birth|\bdob\b|birth.?date|age.?(gate|verif|check)|minimum.?age|over (13|18)"),
    ("FD-45", "Do Not Sell / GPC", r"do.?not.?sell|do.?not.?share|privacy.?choices|globalPrivacyControl|sec-gpc"),
    ("FD-43", "consent banner / CMP", r"cookie.?consent|consent.?banner|cookiebot|onetrust|osano|termly|iubenda|klaro|hasConsent|analytics.?consent|opt_?in_?capturing"),
    ("FD-46", "SMS consent / STOP handling", r"sms.?consent|\btcpa\b|consentToSms|sms_?opt|\bSTOP\b"),
    ("FD-47", "email unsubscribe", r"unsubscribe|list-unsubscribe|email.?preferences"),
    ("FD-14", "online cancellation", r"cancel.?subscription|cancelSubscription|billing.?portal|billingPortal|customer.?portal|cancel_at_period_end|subscriptions\.(cancel|del)"),
    ("FD-24", "consent / e-sign audit trail", r"consent.?(log|record|event)|consented_?at|consentedAt|agreed_?at|accepted_?at|terms_?version|termsVersion|\besign\b|e-sign"),
    ("FD-22", "audit log", r"audit.?log|audit_?trail|auditLog|append.?only"),
    ("FD-02", "reconciliation job / break queue", r"reconcil|\brecon\b|statement.?match|settlement.?report|\bbreaks?\b.{0,20}(queue|table)|mismatch"),
    ("FD-03", "claims register / substantiation", r"claims?.?register|substantiat|claim.?evidence|marketing.?claims"),
    ("FD-05", "dispute deadline tracking", r"provisional.?credit|business.?days?|investigation.?(deadline|due)|due_?at|deadline"),
    ("FD-08", "server-side onboarding policy", r"(blocked|restricted|prohibited|allowed|supported)_?(states|countries|jurisdictions|business(es)?|mccs?)|risk_?(rating|tier|score)|onboarding.?polic"),
    ("FD-12", "partner abstraction / exit plan", r"(bank|baas|banking|ledger|kyc|payment)_?(provider|adapter|gateway)\b|(Bank|Baas|Banking|Kyc|Payment)(Provider|Adapter|Gateway)\b|exit.?plan|migration.?runbook"),
    ("FD-13", "data retention / deletion", r"retention|purge|delete_?after|data.?deletion|right.?to.?delete|deletion.?request"),
    ("FD-21", "redaction before AI / vendor calls", r"redact|scrub|mask(ed|ing)?_?pii|pii.?filter|zero.?data.?retention|\bzdr\b|data.?processing.?agreement|\bdpa\b"),
    ("FD-31", "wind-down / per-customer balance export", r"wind.?down|beneficial.?owner|balance.?export|export.?balances|subledger.?(file|export)"),
    ("FD-58", "privacy notice / sharing opt-out", r"privacy.?notice|privacy.?policy|\bglba\b|opt.?out|reg(ulation)?.?p\b"),
    ("FD-H1", "BAA / business associate", r"\bbaa\b|business.?associate"),
    ("FD-52", "LLM guardrails", r"guardrail|moderation|prompt.?injection|requires?.?approval|human.?in.?the.?loop|allowed_?tools"),
]


# --------------------------------------------------------------------------
# Platforms: which playbook sections apply (fd.py --platform <keys>).
# --------------------------------------------------------------------------
PLATFORMS = [
    ("stripe", r"\bstripe\b|@stripe/"),
    ("cloudflare", r"wrangler|@cloudflare/|cloudflare:workers|\bTurnstile\b"),
    ("supabase", r"@supabase/|supabase\."),
    ("plaid", r"\bplaid\b|react-plaid-link"),
    ("vercel-nextjs", r"\bnext/|from ['\"]next['\"]|\"next\"\s*:|vercel"),
    ("firebase", r"firebase|firestore"),
    ("auth", r"@clerk/|auth0|next-auth|@auth/|supabase\.auth|firebase/auth|lucia"),
    ("aws", r"aws-sdk|@aws-sdk/|boto3|AWS::|aws_s3|aws_iam"),
    ("baas", r"unit\.co|@unit-finance|synctera|treasury.?prime|column\.com|stripe.?treasury|increase\.com|lithic|marqeta|sponsor.?bank|\bfbo\b"),
    ("kyc", r"\bpersona\b|alloy|socure|onfido|jumio|sardine|middesk|complyadvantage|chainalysis|trm.?labs"),
    ("messaging", r"twilio|vonage|sendgrid|\bresend\b|postmark|mailgun"),
    ("llm", r"openai|@anthropic-ai|\banthropic\b|@ai-sdk|langchain|gemini|generateText|streamText"),
    ("observability", r"@sentry/|sentry_sdk|posthog|segment|mixpanel|amplitude|datadog|logrocket|fullstory"),
    ("orm", r"prisma|drizzle|typeorm|sequelize|sqlalchemy|knex"),
]

# Safeguards worth looking for once a signal shows up. Missing ones are leads.
EXPECT = {
    "money movement": ["FD-01", "FD-02", "FD-04", "FD-05", "FD-06", "FD-07", "FD-09", "FD-16", "FD-17", "FD-22", "FD-31", "FD-63", "FD-64", "FD-66", "FD-67"],
    "stored balances": ["FD-01", "FD-02", "FD-16", "FD-31"],
    "cards": ["FD-18"],
    "bank data": ["FD-13", "FD-20", "FD-58", "FD-68"],
    "lending/credit": ["FD-25", "FD-69", "FD-71"],
    "investing/crypto": [],
    "PII (gov IDs)": ["FD-13", "FD-20", "FD-23", "FD-32", "FD-58"],
    "health data": ["FD-H1"],
    "LLM usage": ["FD-21", "FD-52"],
    "email sending": ["FD-47"],
    "SMS sending": ["FD-46"],
    "subscriptions": ["FD-14"],
    "EU users": ["FD-E3", "FD-E8"],
    "business customers": ["FD-65"],
    "auth": ["FD-34", "FD-37", "FD-38"],
}


def iter_files(root: Path, coverage: dict):
    # Keep the scanner nosy about code, never about files outside the patient.
    def skipped(path, reason):
        coverage["skipped"].append({"path": str(Path(path).relative_to(root)), "reason": reason})

    def walk_error(error):
        skipped(error.filename or root, "directory unreadable")

    for dirpath, dirnames, filenames in os.walk(root, onerror=walk_error):
        retained = []
        for name in dirnames:
            directory = Path(dirpath) / name
            if directory.is_symlink():
                skipped(directory, "symlink")
            elif name in SKIP_DIRS:
                coverage["excluded_directories"] += 1
            else:
                retained.append(name)
        dirnames[:] = retained
        for name in filenames:
            p = Path(dirpath) / name
            ext = ".env" if name.startswith(".env") else p.suffix.lower()
            if name in SKIP_FILES or (ext not in ALL and ext != ".env" and name != ".gitignore"):
                coverage["excluded_files"] += 1
                continue
            try:
                # O_NOFOLLOW closes the symlink race between checking and opening.
                if not hasattr(os, "O_NOFOLLOW") and os.path.islink(p):  # Windows: no O_NOFOLLOW, check first
                    raise OSError("symlink")
                fd = os.open(p, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0) | getattr(os, "O_BINARY", 0))
                with os.fdopen(fd, "rb") as stream:
                    if not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):
                        skipped(p, "not a regular file")
                        continue
                    data = stream.read(MAX_BYTES + 1)
                if len(data) > MAX_BYTES:
                    skipped(p, "oversized")
                    continue
                text = data.decode("utf-8")
            except UnicodeError:
                skipped(p, "invalid UTF-8")
                continue
            except OSError:
                skipped(p, "unreadable or symlink")
                continue
            coverage["scanned_files"] += 1
            yield p, ext, text


ROUTE_RULES = [
    (re.compile(r"^(?:src/)?app/(?P<p>.*?)/?(?:page|route)\.(?:t|j)sx?$"), "next-app"),
    (re.compile(r"^(?:src/)?pages/(?P<p>.*)\.(?:t|j)sx?$"), "next-pages"),
    (re.compile(r"^app/routes/(?P<p>.*)\.(?:t|j)sx?$"), "remix"),
    (re.compile(r"^src/routes/(?P<p>.*?)/?\+(?:page|server|layout)(?:\.server)?\.(?:svelte|ts|js)$"), "sveltekit"),
]


def route_for(rel: str) -> str | None:
    """Best-effort URL path for a file in common web frameworks."""
    rel = rel.replace("\\", "/")
    for rx, kind in ROUTE_RULES:
        m = rx.match(rel)
        if not m:
            continue
        p = m.group("p")
        if kind == "remix":
            p = p.replace(".", "/").replace("_index", "")
        segs = [s for s in p.split("/") if s and not (s.startswith("(") and s.endswith(")")) and s != "index"]
        if kind == "next-pages" and segs[:1] == ["_app"]:
            return None
        return "/" + "/".join(segs)
    return None


def is_test(rel: str) -> bool:
    low = rel.lower()
    return bool(re.search(r"(^|/)(tests?|__tests__|spec|e2e|cypress|playwright)/|\.(test|spec)\.|_test\.|(^|/)test_", low))


def snippet(line: str, ext: str) -> str:
    # A friendly report should never become a second copy of someone's secrets.
    # Pattern redaction cannot cover arbitrary passwords, PII, or private keys.
    return "[source omitted; inspect this location locally]"


def stack_summary(root: Path, texts: dict) -> list[str]:
    found: list[str] = []
    if "package.json" in texts:
        try:
            data = json.loads(texts["package.json"])
            deps = {**data.get("dependencies", {}), **data.get("devDependencies", {})}
            known = ["next", "react", "react-native", "expo", "vue", "svelte", "express", "fastify",
                     "@nestjs/core", "prisma", "@prisma/client", "drizzle-orm", "@supabase/supabase-js",
                     "firebase", "stripe", "plaid", "@interledger/open-payments", "@clerk/nextjs",
                     "next-auth", "openai", "@anthropic-ai/sdk", "ai", "twilio", "resend", "@sendgrid/mail",
                     "@upstash/ratelimit", "@sentry/nextjs", "posthog-js"]
            found += [k for k in known if k in deps]
            found.append(f"({len(deps)} npm deps total)")
        except (ValueError, OSError):
            found.append("package.json (unparseable)")
    for f in ["requirements.txt", "pyproject.toml", "Gemfile", "go.mod", "Cargo.toml", "pubspec.yaml"]:
        if (root / f).exists():
            found.append(f)
    for d in ["prisma/schema.prisma", "supabase", "firebase.json", "vercel.json", "Dockerfile", ".github/workflows"]:
        if (root / d).exists():
            found.append(d)
    return found


def hygiene(root: Path, n_src: int, n_test: int, texts: dict) -> list[str]:
    out = [f"test files: {n_test} vs source files: {n_src} (ratio {n_test / max(n_src, 1):.2f})"]
    envs = [p.name for p in root.glob(".env*") if p.is_file()]
    gi = texts.get(".gitignore", "")
    ignored = bool(re.search(r"^\s*\.env", gi, re.M))
    if envs:
        out.append(f"env files present: {', '.join(envs)} · .gitignore covers .env: {'yes' if ignored else 'NO'}")
    if (root / ".git").exists():
        try:
            # Repo-level git config is untrusted: neutralize anything that can run a program.
            git = ["git", "-c", "core.fsmonitor=false", "-c", "core.hooksPath=/dev/null", "-c", "core.sshCommand=false",
                   "-c", "protocol.allow=never", "-C", str(root), "ls-files", "-z"]
            env = {**os.environ, "GIT_CONFIG_NOSYSTEM": "1", "GIT_TERMINAL_PROMPT": "0", "GIT_OPTIONAL_LOCKS": "0"}
            tracked = subprocess.run(git, capture_output=True, text=True, timeout=20, env=env).stdout.split("\0")
            bad = [t for t in tracked if re.search(r"(^|/)\.env(\.|$)", t) and not t.endswith((".example", ".sample", ".template"))]
            if bad:
                out.append(f"TRACKED env files in git: {', '.join(bad[:10])}")
        except (OSError, subprocess.SubprocessError):
            pass
    lock = any((root / f).exists() for f in ["package-lock.json", "yarn.lock", "pnpm-lock.yaml", "bun.lockb", "poetry.lock", "uv.lock"])
    out.append(f"lockfile committed: {'yes' if lock else 'NO'}")
    if "package.json" in texts:
        try:
            data = json.loads(texts["package.json"])
            deps = sorted({**data.get("dependencies", {}), **data.get("devDependencies", {})})
            out.append(f"npm dependencies: {len(deps)} (inspect names locally)")
            scripts = data.get("scripts", {})
            risky = {k: v for k, v in scripts.items() if re.search(r"skip-permissions|--yolo|curl .*\|\s*(ba)?sh", v)}
            if risky:
                out.append(f"risky npm scripts: {len(risky)} (inspect package.json locally)")
        except (ValueError, OSError):
            pass
    if "requirements.txt" in texts:
        names = [re.split(r"[<>=~!\[; ]", l.strip())[0] for l in texts["requirements.txt"].splitlines() if l.strip() and not l.startswith("#")]
        out.append(f"pip requirement lines: {len(names)} (inspect names locally)")
    return out


def scan(root: Path, max_hits: int) -> dict:
    risk_res = [(rid, label, re.compile(rx, fl), exts) for rid, label, rx, exts, fl in RISKS]
    sig_res = [(name, re.compile(rx, I), exts) for name, rx, exts in SIGNALS]
    mit_res = [(mid, label, re.compile(rx, I)) for mid, label, rx in MITIGATIONS]
    combo_res = [(cid, label, re.compile(a, I), re.compile(b, I)) for cid, label, a, b in COMBOS]
    plat_res = [(k, re.compile(rx, I)) for k, rx in PLATFORMS]
    plats: set[str] = set()

    hits: dict[tuple[str, str], list[str]] = {(r[0], r[1]): [] for r in risk_res}
    hits.update({(c[0], c[1]): [] for c in combo_res})
    counts: dict[tuple[str, str], int] = {k: 0 for k in hits}
    signals: dict[str, set[str]] = {s[0]: set() for s in sig_res}
    mitig: dict[tuple[str, str], str | None] = {(m[0], m[1]): None for m in mit_res}
    n_src = n_test = 0
    texts = {}
    coverage = {"scanned_files": 0, "excluded_files": 0, "excluded_directories": 0, "skipped": []}

    for p, ext, text in iter_files(root, coverage):
        rel = str(p.relative_to(root))
        if rel in {"package.json", "requirements.txt", ".gitignore"}:
            texts[rel] = text
        test = is_test(rel)
        if not test:
            for key, rx in plat_res:
                if key not in plats and (rx.search(text) or rx.search(rel)):
                    plats.add(key)
        if ext in CODE:
            n_test += test
            n_src += not test
        lines = text.splitlines()
        for name, rx, exts in sig_res:
            if ext in exts and not test and (rx.search(text) or (name == "money movement" and PATH_RISKS["FD-09"].search(rel))):
                signals[name].add(rel)
        for mid, label, rx in mit_res:
            if mitig[(mid, label)] is None and ext != ".env":
                m = rx.search(text)
                if m:
                    ln = text.count("\n", 0, m.start()) + 1
                    mitig[(mid, label)] = f"{rel}:{ln}"
        if test:
            continue  # risk hits in tests are noise
        if ext in CODE:
            for cid, label, first, second in combo_res:
                m = first.search(text)
                if m and second.search(text):
                    counts[(cid, label)] += 1
                    if len(hits[(cid, label)]) < max_hits:
                        ln = text.count("\n", 0, m.start()) + 1
                        hits[(cid, label)].append(f"{rel}:{ln}  {snippet('', ext)}")
        for rid, label, rx, exts in risk_res:
            if ext not in exts:
                continue
            path_hit = rid in PATH_RISKS and ext in CODE and bool(PATH_RISKS[rid].search(rel))
            for i, line in enumerate(lines, 1):
                if rx.search(line) or (path_hit and i == 1):
                    counts[(rid, label)] += 1
                    if len(hits[(rid, label)]) < max_hits:
                        hits[(rid, label)].append(f"{rel}:{i}  {snippet(line, ext)}")
                    if path_hit:
                        path_hit = False

    return {
        "root": str(root),
        "stack": stack_summary(root, texts),
        "coverage": {**coverage, "complete": bool(coverage["scanned_files"]) and not coverage["skipped"]},
        "signals": {k: sorted(v)[:5] + ([f"(+{len(v) - 5} more)"] if len(v) > 5 else []) for k, v in signals.items() if v},
        "risks": [{"id": k[0], "label": k[1], "count": counts[k], "hits": v} for k, v in hits.items() if counts[k]],
        "mitigations": [{"id": k[0], "label": k[1], "found_at": v} for k, v in mitig.items()],
        "hygiene": hygiene(root, n_src, n_test, texts),
        "platforms": [k for k, _ in PLATFORMS if k in plats],
        "routes": {f: r for f in {h.split(":")[0] for x in hits.values() for h in x} if (r := route_for(f))},
        "missing_safeguards": missing_safeguards(signals, mitig),
    }


def missing_safeguards(signals: dict, mitig: dict) -> list[str]:
    """Safeguards expected for the detected signals that never appeared."""
    found = {k[0] for k, v in mitig.items() if v}
    known = {k[0] for k in mitig}
    want: list[str] = []
    for name, files in signals.items():
        if files:
            for fd in EXPECT.get(name, []):
                if fd in known and fd not in found and fd not in want:
                    want.append(fd)
    return sorted(want, key=lambda x: (x[3] in "HE", x))


def _tiers() -> dict[str, int]:
    """Severity rank per FD id from the catalog (0 = red ... 3 = green)."""
    cat = Path(__file__).resolve().parent.parent / "references" / "catalog.md"
    rank = {}
    try:
        for line in cat.read_text(encoding="utf-8").splitlines():
            m = re.match(r"\| (FD-[HE]?\d+) \| [^|]+ \| [^|]+ \| ([^|]+) \|", line)
            if m:
                tier = m.group(2)
                rank[m.group(1)] = next((i for i, e in enumerate("🔴🟠🟡🟢") if e in tier), 3)
    except OSError:
        pass
    return rank


def _compact(hits: list[str], limit: int = 4, routes: dict | None = None) -> str:
    """'a.ts:5', 'a.ts:6', 'b.ts:1' -> 'a.ts:5,6 · b.ts:1'."""
    by_file: dict[str, list[str]] = {}
    for h in hits:
        loc = h.split("  ", 1)[0]
        f, _, ln = loc.rpartition(":")
        by_file.setdefault(f, []).append(ln)
    routes = routes or {}
    parts = [f"{f}:{','.join(lns[:6])}" + (f" → {routes[f]}" if f in routes else "") for f, lns in list(by_file.items())[:limit]]
    more = len(by_file) - limit
    return " · ".join(parts) + (f" · +{more} files" if more > 0 else "")


def print_brief(r: dict) -> None:
    """Token-cheap digest for agents. Same facts as --verbose, a fraction of the size."""
    rank = _tiers()
    cov = r["coverage"]
    status = "complete" if cov["complete"] else f"INCOMPLETE ({len(cov['skipped'])} skipped)"
    print(f"FINTECH DOCTOR scan v{VERSION} · {Path(r['root']).name} · {cov['scanned_files']} files · coverage {status}")
    print("candidates are places to read, not findings · source text never printed")
    if r["platforms"]:
        print("platforms: " + ", ".join(r["platforms"]))
    if r["signals"]:
        print("signals: " + ", ".join(r["signals"]))
    risks = sorted(r["risks"], key=lambda x: (rank.get(x["id"], 3), x["id"]))
    print("candidates:" if risks else "candidates: none")
    for item in risks:
        print(f"  {item['id']} {item['label']} ×{item['count']} · {_compact(item['hits'], routes=r.get('routes'))}")
    seen = [f"{m['id']} {m['found_at']}" for m in r["mitigations"] if m["found_at"]]
    if seen:
        print("safeguards seen (confirm they're on the right path): " + " · ".join(seen))
    if r["missing_safeguards"]:
        print("safeguards not seen: " + " ".join(r["missing_safeguards"]))
    print("hygiene: " + " | ".join(r["hygiene"]))
    # Candidates always; missing safeguards only when red/orange (cheap to skip the rest).
    key = lambda x: (rank.get(x, 3), x)
    cands = sorted({x["id"] for x in risks}, key=key)
    want = cands + sorted({m for m in r["missing_safeguards"] if rank.get(m, 3) <= 1} - set(cands), key=key)
    if want:
        cmd = "python3 <skill-dir>/scripts/fd.py " + " ".join(want[:18])
        if r["platforms"]:
            cmd += " --platform " + ",".join(r["platforms"])
        print("next: " + cmd + (f"  (+{len(want) - 18} lower-tier ids: {' '.join(want[18:])})" if len(want) > 18 else ""))


def print_text(r: dict) -> None:
    bar = "=" * 72
    print(bar)
    print(f" Fintech Doctor by Blaze · scan v{VERSION} :: {r['root']}")
    print(" Candidates only. Read each one in context before calling it a finding.")
    print(bar)
    print("\n[COVERAGE]", json.dumps(r["coverage"]))
    print(" Coverage is limited to supported files; this is not a compliance clearance.")
    print("\n[STACK]")
    for s in r["stack"] or ["(nothing recognized)"]:
        print(f"  {s}")
    print("\n[SIGNALS] what this app touches (files)")
    for k, v in r["signals"].items():
        print(f"  {k}: {', '.join(v)}")
    print("\n[RISK CANDIDATES]")
    if not r["risks"]:
        print("  (none)")
    for item in r["risks"]:
        more = f" (showing {len(item['hits'])} of {item['count']})" if item["count"] > len(item["hits"]) else ""
        print(f"\n  {item['id']} · {item['label']} — {item['count']} hit(s){more}")
        for h in item["hits"]:
            print(f"    {h}")
    print("\n[MITIGATIONS] FOUND = keyword exists somewhere (verify it's on the right path)")
    for m in r["mitigations"]:
        status = f"FOUND     {m['found_at']}" if m["found_at"] else "NOT FOUND"
        print(f"  {m['id']:<6} {status:<60} {m['label']}")
    print("\n[HYGIENE]")
    for h in r["hygiene"]:
        print(f"  {h}")
    print()


_CTRL = re.compile(r"[\x00-\x08\x0b-\x1f\x7f-\x9f]")


class _SafeStream:
    """Strip terminal control characters (ESC, C1) from text output: file names in a hostile
    repo must not be able to rewrite the terminal, set its title or touch the clipboard."""
    def __init__(self, inner):
        self.inner = inner

    def write(self, s):
        return self.inner.write(_CTRL.sub("?", s))

    def flush(self):
        self.inner.flush()

    def __getattr__(self, name):
        return getattr(self.inner, name)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("root", nargs="?", default=".")
    ap.add_argument("--max-hits", type=int, default=12)
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--verbose", action="store_true", help="long human-readable output instead of the brief digest")
    ap.add_argument("--fail-on-candidates", action="store_true", help="exit 1 when risk candidates exist")
    a = ap.parse_args()
    if a.max_hits < 1:
        ap.error("--max-hits must be at least 1")
    root = Path(a.root).resolve()
    if not root.is_dir():
        print(f"not a directory: {root}", file=sys.stderr)
        return 2
    result = scan(root, a.max_hits)
    if a.json:
        print(json.dumps(result, indent=2))
    else:
        sys.stdout = _SafeStream(sys.stdout)
        (print_text if a.verbose else print_brief)(result)
    if not result["coverage"]["complete"]:
        return 2
    return 1 if a.fail_on_candidates and result["risks"] else 0


if __name__ == "__main__":
    sys.exit(main())
