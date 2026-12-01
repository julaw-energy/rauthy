use crate::common::{
    USER_PASSWORD, create_login_user, get_auth_headers, get_backend_url, login_session_init_client,
};
use crate::fork_common::check_status;
use reqwest::header::{COOKIE, HeaderValue};
use serde_json::Value;
use std::error::Error;

/// The language selector on the account page saves the language of the signed-in user: the
/// `locale` cookie is stored as `users.language`, and the user the API returns follows at once.
/// The write used to leave the cached user untouched, so the API kept the old language.
#[tokio::test]
async fn test_account_language_selector_is_saved_for_the_user() -> Result<(), Box<dyn Error>> {
    let client = reqwest::Client::new();
    let admin = get_auth_headers().await?;
    let email = "fork-language@localhost";
    let user = create_login_user(&client, &admin, email, "Lang", USER_PASSWORD).await?;
    let backend = get_backend_url();

    let language = async || -> Result<String, Box<dyn Error>> {
        let res = client
            .get(format!("{backend}/users/{}", user.id))
            .headers(admin.clone())
            .send()
            .await?;
        let body: Value = check_status(res, 200).await?.json().await?;
        Ok(body["language"].as_str().unwrap_or_default().to_string())
    };

    // this also puts the user into the cache, where the stale value used to stay
    assert_eq!(language().await?, "en");

    let (session, _) = login_session_init_client(email, USER_PASSWORD).await;
    for locale in ["de", "fr", "en"] {
        let mut headers = session.clone();
        let cookie = format!(
            "{}; locale={locale}",
            session
                .get(COOKIE)
                .and_then(|v| v.to_str().ok())
                .unwrap_or_default()
        );
        headers.insert(COOKIE, HeaderValue::from_str(&cookie)?);
        let res = client
            .post(format!("{backend}/update_language"))
            .headers(headers)
            .send()
            .await?;
        check_status(res, 200).await?;
        assert_eq!(
            language().await?,
            locale,
            "the API must show the saved language"
        );
    }

    Ok(())
}
