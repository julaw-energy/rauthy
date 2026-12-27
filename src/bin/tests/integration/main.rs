//! All integration tests live in this single test binary. One module per tested area, shared
//! fixtures and assertion helpers in `common`. A new area adds a file and one `mod` line.

#[allow(dead_code)]
mod common;

mod api_keys;
mod atproto;
mod auth_flow;
mod backchannel_logout;
mod bcl_logout_validation;
mod client_binding;
mod clients;
mod clients_dyn;
mod cust_attrs;
mod device_refresh;
mod federated_email;
mod generic;
mod group_admin;
mod groups;
mod i18n;
mod idp_hint;
mod jwks_mldsa;
mod logout_redirect;
mod mfa_admin_assurance;
mod mfa_select;
mod otp_email_secret;
mod password_policy;
mod provider_callback;
mod provider_claim_mappings;
mod provider_hide_login;
mod provider_link;
mod provider_userinfo;
mod pwd_reset;
mod refresh_session_logout;
mod resource_indicators;
mod roles;
mod scopes;
mod token_exchange;
mod users;

// FORK: our own integration tests, `fork_` keeps them apart from upstream's in a merge
mod fork_account_language;
mod fork_client_access_rules;
mod fork_client_logo;
#[allow(dead_code)]
mod fork_common;
mod fork_fed_cm_attacks;
#[allow(dead_code)]
mod fork_fed_cm_common;
mod fork_fed_cm_gate;
mod fork_hidden_profile_fields;
mod fork_new_users_and_reminders;
mod fork_provider_trust_mfa;
mod fork_system_user_and_audit;
mod fork_user_groups;
