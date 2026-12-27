//! Security counters for Prometheus (fork-only; upstream only exports the generic HTTP metrics).
//!
//! Everything lands in `prometheus::default_registry()`, which `server.rs` shares with the HTTP metrics, so it is
//! served on the same `/metrics` endpoint (`METRICS_ENABLE`). The counters are always updated (one atomic add), the
//! endpoint is the only thing that is optional. Labels are small, fixed sets: never an IP, e-mail, user or client id.

use prometheus::{IntCounterVec, IntGaugeVec, Opts, default_registry};
use std::fmt::Debug;
use std::sync::LazyLock;
use tracing::warn;

fn counter(name: &str, help: &str, labels: &[&str]) -> IntCounterVec {
    let c = IntCounterVec::new(Opts::new(name, help).namespace("rauthy"), labels).unwrap();
    if let Err(err) = default_registry().register(Box::new(c.clone())) {
        warn!(?err, "registering metric {name}");
    }
    c
}

static EVENTS: LazyLock<IntCounterVec> = LazyLock::new(|| {
    counter(
        "events_total",
        "Rauthy events by type and level (invalid logins, IP blacklisted, credential stuffing, suspicious scans, ...)",
        &["type", "level"],
    )
});

static AUTH_FAILURES: LazyLock<IntCounterVec> = LazyLock::new(|| {
    counter(
        "auth_failures_total",
        "Rejected credentials and blocked requests by kind (API keys, client secrets, hosts, sessions, ...)",
        &["kind"],
    )
});

static LOGIN_ATTEMPTS: LazyLock<IntCounterVec> = LazyLock::new(|| {
    counter(
        "login_attempts_total",
        "Password / bind logins by result, for the web login and LDAP binds",
        &["result"],
    )
});

static LDAP_BINDS: LazyLock<IntCounterVec> = LazyLock::new(|| {
    counter(
        "ldap_binds_total",
        "LDAP binds by result: success, failure, blacklisted",
        &["result"],
    )
});

static BUILD_INFO: LazyLock<IntGaugeVec> = LazyLock::new(|| {
    let g = IntGaugeVec::new(
        Opts::new(
            "build_info",
            "Always 1, the label carries the running version",
        )
        .namespace("rauthy"),
        &["version"],
    )
    .unwrap();
    if let Err(err) = default_registry().register(Box::new(g.clone())) {
        warn!(?err, "registering metric build_info");
    }
    g
});

/// What was rejected. Every variant is one label value of `rauthy_auth_failures_total{kind}`.
#[derive(Debug, Clone, Copy)]
pub enum AuthFailure {
    /// `Authorization: API-Key ...` that has no `name$secret` shape
    ApiKeyMalformed,
    /// the key name does not exist: a scan for key names
    ApiKeyUnknown,
    ApiKeyExpired,
    /// name exists, secret wrong: a brute force against a real key
    ApiKeyBadSecret,
    /// wrong or missing `client_secret` at a token / device endpoint
    ClientSecret,
    KvSecret,
    PamHostSecret,
    /// a session cookie that is expired, from another IP, or has no valid CSRF token
    SessionInvalid,
    /// browser Sec-Fetch headers say a cross-origin request
    SecHeaderViolation,
    /// request from a blacklisted IP
    IpBlacklisted,
    /// request from a blocked country (geoblocking)
    GeoBlocked,
}

impl AuthFailure {
    fn as_str(self) -> &'static str {
        match self {
            Self::ApiKeyMalformed => "api_key_malformed",
            Self::ApiKeyUnknown => "api_key_unknown",
            Self::ApiKeyExpired => "api_key_expired",
            Self::ApiKeyBadSecret => "api_key_bad_secret",
            Self::ClientSecret => "client_secret_invalid",
            Self::KvSecret => "kv_secret_invalid",
            Self::PamHostSecret => "pam_host_secret_invalid",
            Self::SessionInvalid => "session_invalid",
            Self::SecHeaderViolation => "sec_header_violation",
            Self::IpBlacklisted => "ip_blacklisted",
            Self::GeoBlocked => "geo_blocked",
        }
    }
}

pub fn auth_failure(kind: AuthFailure) {
    AUTH_FAILURES.with_label_values(&[kind.as_str()]).inc();
}

/// Called for every event this node creates (not for the copies it receives from other nodes).
pub fn event(typ: &impl Debug, level: &impl Debug) {
    EVENTS
        .with_label_values(&[&format!("{typ:?}"), &format!("{level:?}")])
        .inc();
}

pub fn login_attempt(success: bool) {
    LOGIN_ATTEMPTS
        .with_label_values(&[if success { "success" } else { "failure" }])
        .inc();
}

pub fn ldap_bind(result: &'static str) {
    LDAP_BINDS.with_label_values(&[result]).inc();
}

/// Registers everything once at startup, so every series is exported from the first scrape on.
pub fn init() {
    BUILD_INFO
        .with_label_values(&[env!("CARGO_PKG_VERSION")])
        .set(1);
    for kind in [
        AuthFailure::ApiKeyMalformed,
        AuthFailure::ApiKeyUnknown,
        AuthFailure::ApiKeyExpired,
        AuthFailure::ApiKeyBadSecret,
        AuthFailure::ClientSecret,
        AuthFailure::KvSecret,
        AuthFailure::PamHostSecret,
        AuthFailure::SessionInvalid,
        AuthFailure::SecHeaderViolation,
        AuthFailure::IpBlacklisted,
        AuthFailure::GeoBlocked,
    ] {
        AUTH_FAILURES.with_label_values(&[kind.as_str()]);
    }
    for result in ["success", "failure"] {
        LOGIN_ATTEMPTS.with_label_values(&[result]);
    }
    for result in ["success", "failure", "blacklisted"] {
        LDAP_BINDS.with_label_values(&[result]);
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn counters_are_exported() {
        init();
        auth_failure(AuthFailure::ApiKeyBadSecret);
        login_attempt(false);
        #[derive(Debug)]
        enum T {
            InvalidLogins,
        }
        #[derive(Debug)]
        enum L {
            Warning,
        }
        event(&T::InvalidLogins, &L::Warning);
        let text = prometheus::TextEncoder::new()
            .encode_to_string(&default_registry().gather())
            .unwrap();
        assert!(text.contains("rauthy_auth_failures_total{kind=\"api_key_bad_secret\"}"));
        assert!(text.contains("rauthy_login_attempts_total{result=\"failure\"}"));
        assert!(
            text.contains("rauthy_events_total{level=\"Warning\",type=\"InvalidLogins\"} 1"),
            "{text}"
        );
        assert!(text.contains("rauthy_build_info{version="));
    }
}
