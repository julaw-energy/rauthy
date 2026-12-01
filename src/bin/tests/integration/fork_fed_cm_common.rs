//! Helpers shared by the FedCM integration tests (`zzp_fed_cm_gate`, `zzq_fed_cm_attacks`).

use crate::common::{
    CLIENT_ID, USER_PASSWORD, cookie_csrf_headers_from_res, create_login_user, get_auth_headers,
    get_backend_url, get_solved_pow,
};
use crate::fork_common::check_status;
use rauthy_api_types::oidc::LoginRequest;
use reqwest::header::{COOKIE, ORIGIN};
use serde_json::{Value, json};
use std::cell::RefCell;
use std::error::Error;

pub const ORIGIN_OK: &str = "http://localhost:3000";
pub const REDIRECT: &str = "http://localhost:3000/oidc/callback";
pub const LOGGED_OUT: &str = "http://localhost:3000/logged-out";
pub const PREFIX: &str = "fedcm_gate_";

// The user a FedCM test signs in with. Each test has a user of its own: since 0.38 a consent revoke
// ends every session of the user, and the tests run in parallel against one backend, so a revoke
// for the shared admin would log out the admin session of all the other tests. `#[tokio::test]`
// runs on a current-thread runtime, so the test thread is the one that sets and reads this.
thread_local! {
    static USER: RefCell<&'static str> = const { RefCell::new("") };
}

/// The email of this test's own user, see [`use_own_user`].
pub fn user() -> &'static str {
    let email = USER.with(|u| *u.borrow());
    assert!(!email.is_empty(), "call `use_own_user` first");
    email
}

/// Creates a fresh user with the `user` role for this test (a left-over of a prior run is deleted
/// first) and makes it the one the helpers below sign in with.
pub async fn use_own_user(email: &'static str) -> Result<(), Box<dyn Error>> {
    let admin = get_auth_headers().await?;
    create_login_user(
        &reqwest::Client::new(),
        &admin,
        email,
        "FedCM",
        USER_PASSWORD,
    )
    .await?;
    USER.with(|u| *u.borrow_mut() = email);
    Ok(())
}

/// Creates a public client that FedCM may serve for `ORIGIN_OK`, then lets `tweak` change it
pub async fn make_client(id: &str, tweak: impl FnOnce(&mut Value)) -> Result<(), Box<dyn Error>> {
    assert!(id.starts_with("fedcm_"));
    let url = format!("{}/clients", get_backend_url());
    let res = reqwest::Client::new()
        .post(&url)
        .headers(get_auth_headers().await?)
        .json(&json!({
            "id": id,
            "name": id,
            "confidential": id.contains("_conf"),
            "redirect_uris": [REDIRECT],
        }))
        .send()
        .await?;
    let mut client: Value = check_status(res, 200).await?.json().await?;
    client["allowed_origins"] = json!([ORIGIN_OK]);
    client["challenges"] = json!(["S256", "plain"]);
    client["default_scopes"] = json!(["openid", "email"]);
    client["post_logout_redirect_uris"] = json!([LOGGED_OUT]);
    tweak(&mut client);
    let res = reqwest::Client::new()
        .put(format!("{url}/{id}"))
        .headers(get_auth_headers().await?)
        .json(&client)
        .send()
        .await?;
    check_status(res, 200).await?;
    // With `consent.enable` (on in `config-test.toml` since 0.38), FedCM needs a consent grant from
    // an earlier login. A client that refuses the test user on purpose gets none, and its FedCM
    // checks refuse before the consent check is reached.
    grant_consent(id).await;
    Ok(())
}

/// Logs the test user in to `client_id` once on the login page and accepts its consent screen.
/// Best effort: a client that refuses the user simply has no grant afterwards.
pub async fn grant_consent(client_id: &str) {
    let backend = get_backend_url();
    let http = reqwest::Client::new();
    let challenge = "fedcmgateconsentchallengefedcmgateconsentchallenge0123456789";
    let url = format!(
        "{backend}/oidc/authorize?client_id={client_id}&redirect_uri={REDIRECT}\
        &response_type=code&code_challenge={challenge}&code_challenge_method=plain"
    );
    let Ok(res) = http.post(format!("{backend}/oidc/session")).send().await else {
        return;
    };
    let Ok(headers) = crate::common::cookie_csrf_headers_from_res_direct(res).await else {
        return;
    };
    let mut login = LoginRequest {
        email: Some(user().to_string()),
        password: Some(USER_PASSWORD.to_string()),
        pow: get_solved_pow().await,
        client_id: client_id.to_string(),
        redirect_uri: REDIRECT.to_string(),
        scopes: None,
        state: None,
        nonce: Some("MySuperNonce".to_string()),
        code_challenge: Some(challenge.to_string()),
        code_challenge_method: Some("plain".to_string()),
        resource: None,
        resident_key_token: None,
        fwda: None,
        consent: None,
    };
    let send = async |login: &LoginRequest| {
        http.post(&url)
            .headers(headers.clone())
            .json(login)
            .send()
            .await
    };
    let Ok(res) = send(&login).await else {
        return;
    };
    if res.status() != 400 {
        return;
    }
    // only a consent screen is answered, any other refusal is the client's business
    let Ok(err) = res.json::<rauthy_error::ErrorResponse>().await else {
        return;
    };
    if err.error != rauthy_error::ErrorResponseType::ConsentRequired {
        return;
    }
    let content = crate::common::consent_content(&err.message);
    login.consent = Some(crate::common::accept_all(&content));
    login.pow = get_solved_pow().await;
    let _ = send(&login).await;
}

pub async fn put_for(client: &str, what: &str, body: Value) -> Result<(), Box<dyn Error>> {
    let res = reqwest::Client::new()
        .put(format!("{}/clients/{client}/{what}", get_backend_url()))
        .headers(get_auth_headers().await?)
        .json(&body)
        .send()
        .await?;
    check_status(res, 200).await?;
    Ok(())
}

pub async fn my_user_id() -> Result<String, Box<dyn Error>> {
    let res = reqwest::Client::new()
        .get(format!("{}/users", get_backend_url()))
        .headers(get_auth_headers().await?)
        .send()
        .await?;
    let users: Value = check_status(res, 200).await?.json().await?;
    Ok(users
        .as_array()
        .unwrap()
        .iter()
        .find(|u| u["email"] == user())
        .expect("the test user exists")["id"]
        .as_str()
        .unwrap()
        .to_string())
}

/// Logs the test user in the way the browser does and returns the FedCM session cookie
/// (`name=value`), which the browser sends to the FedCM endpoints.
pub async fn fed_cm_cookie() -> Result<String, Box<dyn Error>> {
    let challenge = "oDXug9zfYqfz8ejcqMpALRPXfW8QhbKV2AVuScAt8xrLKDAmaRYQ4yRi2uqcH9ys";
    let url = format!(
        "{}/oidc/authorize?client_id={CLIENT_ID}&redirect_uri=http://localhost:3000/oidc/callback\
        &response_type=code&code_challenge={challenge}",
        get_backend_url()
    );
    let res = check_status(reqwest::get(&url).await?, 200).await?;

    let cookie = res
        .headers()
        .get_all(reqwest::header::SET_COOKIE)
        .iter()
        .filter_map(|c| c.to_str().ok())
        .filter_map(|c| c.split_once(';').map(|(nv, _)| nv))
        .find(|nv| nv.starts_with("__Host-RauthySessionFedCM="))
        .map(str::to_string)
        .expect(
            "a FedCM session cookie: run the test backend with EXPERIMENTAL_FED_CM_ENABLE=true",
        );

    let headers = cookie_csrf_headers_from_res(res).await?;
    let mut login = LoginRequest {
        email: Some(user().to_string()),
        password: Some(USER_PASSWORD.to_string()),
        pow: get_solved_pow().await,
        client_id: CLIENT_ID.to_string(),
        redirect_uri: REDIRECT.to_string(),
        scopes: None,
        state: None,
        nonce: Some("MySuperNonce".to_string()),
        code_challenge: Some(challenge.to_string()),
        code_challenge_method: Some("plain".to_string()),
        resource: None,
        resident_key_token: None,
        fwda: None,
        consent: None,
    };
    let send = async |login: &LoginRequest| {
        reqwest::Client::new()
            .post(&url)
            .headers(headers.clone())
            .json(login)
            .send()
            .await
    };
    let mut res = send(&login).await?;
    // a fresh test user meets the consent screen of the client on its first login
    if res.status() == 400 {
        let err = res.json::<rauthy_error::ErrorResponse>().await?;
        assert_eq!(
            err.error,
            rauthy_error::ErrorResponseType::ConsentRequired,
            "{}",
            err.message
        );
        let content = crate::common::consent_content(&err.message);
        login.consent = Some(crate::common::accept_all(&content));
        login.pow = get_solved_pow().await;
        res = send(&login).await?;
    }
    check_status(res, 202).await?;
    Ok(cookie)
}

pub const NONCE: &str = "fedcmgatenonce";

/// What the browser sends to the ID assertion endpoint. Returns the status and the body.
pub async fn fed_cm_token(
    cookie: &str,
    client_id: &str,
    account_id: &str,
    origin: &str,
) -> Result<(u16, String), Box<dyn Error>> {
    fed_cm_token_nonce(cookie, client_id, account_id, origin, Some(NONCE)).await
}

pub async fn fed_cm_token_nonce(
    cookie: &str,
    client_id: &str,
    account_id: &str,
    origin: &str,
    nonce: Option<&str>,
) -> Result<(u16, String), Box<dyn Error>> {
    let mut form = vec![
        ("client_id", client_id),
        ("account_id", account_id),
        ("disclosure_text_shown", "true"),
    ];
    if let Some(nonce) = nonce {
        form.push(("nonce", nonce));
    }
    let res = reqwest::Client::new()
        .post(format!("{}/fed_cm/token", get_backend_url()))
        .header(COOKIE, cookie)
        .header("sec-fetch-dest", "webidentity")
        .header(ORIGIN, origin)
        .form(&form)
        .send()
        .await?;
    let status = res.status().as_u16();
    Ok((status, res.text().await?))
}

/// The `approved_clients` the account list tells the browser
pub async fn approved_clients(cookie: &str) -> Result<Vec<String>, Box<dyn Error>> {
    let res = reqwest::Client::new()
        .get(format!("{}/fed_cm/accounts", get_backend_url()))
        .header(COOKIE, cookie)
        .header("sec-fetch-dest", "webidentity")
        .send()
        .await?;
    assert_eq!(res.status(), 200);
    let body: Value = res.json().await?;
    Ok(body["accounts"][0]["approved_clients"]
        .as_array()
        .expect("approved_clients")
        .iter()
        .filter_map(|v| v.as_str().map(str::to_string))
        .collect())
}

/// A refusal: the right status, and no token in the answer
pub fn assert_refused(res: &(u16, String), status: u16, why: &str) {
    assert_eq!(res.0, status, "{why}: {}", res.1);
    assert!(
        !res.1.contains("\"token\""),
        "{why}: a token was handed out: {}",
        res.1
    );
}

pub struct Cleanup(pub &'static [&'static str]);

impl Drop for Cleanup {
    fn drop(&mut self) {
        let ids = self.0;
        let _ = std::thread::spawn(move || {
            tokio::runtime::Builder::new_current_thread()
                .enable_all()
                .build()
                .expect("a runtime for the cleanup")
                .block_on(async {
                    if let Ok(headers) = get_auth_headers().await {
                        for id in ids {
                            let _ = reqwest::Client::new()
                                .delete(format!("{}/clients/{id}", get_backend_url()))
                                .headers(headers.clone())
                                .send()
                                .await;
                        }
                    }
                });
        })
        .join();
    }
}
