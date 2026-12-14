//! FORK: `GET /clients/{id}/logo?fallback=false`, which the admin client list uses to tell that a
//! client has no logo of its own.

use crate::common::{create_client, delete_client, get_auth_headers, get_backend_url};
use crate::fork_common::check_status;
use rauthy_api_types::clients::NewClientRequest;
use std::error::Error;

const LOGO: &[u8] = include_bytes!("../../../../assets/logo/rauthy_dark_small.png");

#[tokio::test]
async fn test_client_logo_without_fallback() -> Result<(), Box<dyn Error>> {
    let admin = get_auth_headers().await?;
    let http = reqwest::Client::new();
    let id = "fork-logo-fallback";
    let url = |id: &str| format!("{}/clients/{id}/logo", get_backend_url());

    create_client(
        &http,
        &admin,
        &NewClientRequest {
            id: id.to_string(),
            secret: None,
            name: None,
            confidential: false,
            redirect_uris: vec!["http://test.client.io/callback".to_string()],
            post_logout_redirect_uris: None,
            consent: None,
        },
    )
    .await?;

    // the fallback needs a logo of Rauthy itself, which a fresh database does not have
    let had_logo = http.get(url("rauthy")).send().await?.status() == 200;
    if !had_logo {
        let part = reqwest::multipart::Part::bytes(LOGO)
            .file_name("logo.png")
            .mime_str("image/png")?;
        let res = http
            .put(url("rauthy"))
            .headers(admin.clone())
            .multipart(reqwest::multipart::Form::new().part("logo.png", part))
            .send()
            .await?;
        check_status(res, 200).await?;
    }

    // as before: the logo of Rauthy stands in
    check_status(http.get(url(id)).send().await?, 200).await?;
    check_status(
        http.get(format!("{}?fallback=true", url(id)))
            .send()
            .await?,
        200,
    )
    .await?;
    // the client has none of its own
    check_status(
        http.get(format!("{}?fallback=false", url(id)))
            .send()
            .await?,
        404,
    )
    .await?;
    // Rauthy's own logo is not a fallback for itself
    let rauthy = format!("{}?fallback=false", url("rauthy"));
    check_status(http.get(rauthy).send().await?, 200).await?;

    if !had_logo {
        let res = http
            .delete(url("rauthy"))
            .headers(admin.clone())
            .send()
            .await?;
        check_status(res, 200).await?;
    }
    delete_client(&admin, id).await?;

    Ok(())
}
