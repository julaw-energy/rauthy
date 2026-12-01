//! Helpers of our fork's integration tests that upstream's `common` does not have (anymore).

use reqwest::Response;
use std::error::Error;

/// Panics with the body when `res` does not have the expected status.
pub async fn check_status(res: Response, code: u16) -> Result<Response, Box<dyn Error>> {
    if res.status() != code {
        let status = res.status();
        let err = res.text().await?;
        panic!("Status: {status} - Content: {err:?}");
    }
    Ok(res)
}
