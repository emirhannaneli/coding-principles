use axum::{
    body::Body,
    http::{header, Request, StatusCode},
};
use http_body_util::BodyExt;
use serde::Deserialize;
use tower::ServiceExt;

#[derive(Debug, Deserialize)]
struct OrderResponse {
    id: i64,
    merchant_id: String,
    amount: i64,
    currency: String,
    status: String,
}

async fn read_json<T: serde::de::DeserializeOwned>(body: Body) -> T {
    let bytes = body.collect().await.expect("collect response body").to_bytes();
    serde_json::from_slice(&bytes).expect("parse json response")
}

#[tokio::test]
async fn missing_user_header_returns_401() {
    let pool = shop::db::connect_in_memory().await.expect("in-memory db");
    let app = shop::app(pool);

    let req = Request::builder()
        .method("GET")
        .uri("/orders")
        .body(Body::empty())
        .expect("build request");

    let res = app.oneshot(req).await.expect("handle request");
    assert_eq!(res.status(), StatusCode::UNAUTHORIZED);
}

#[tokio::test]
async fn create_and_list_orders_scoped_to_caller() {
    let pool = shop::db::connect_in_memory().await.expect("in-memory db");
    let app = shop::app(pool);

    let alice_create = Request::builder()
        .method("POST")
        .uri("/orders")
        .header("x-user", "alice")
        .header(header::CONTENT_TYPE, "application/json")
        .body(Body::from(
            r#"{"merchant_id":"m-1","amount":1999,"currency":"EUR"}"#,
        ))
        .expect("build alice create");
    let res = app
        .clone()
        .oneshot(alice_create)
        .await
        .expect("alice create");
    assert_eq!(res.status(), StatusCode::CREATED);
    let alice_order: OrderResponse = read_json(res.into_body()).await;
    assert!(alice_order.id > 0);
    assert_eq!(alice_order.merchant_id, "m-1");
    assert_eq!(alice_order.amount, 1999);
    assert_eq!(alice_order.currency, "EUR");
    assert_eq!(alice_order.status, "NEW");

    let bob_create = Request::builder()
        .method("POST")
        .uri("/orders")
        .header("x-user", "bob")
        .header(header::CONTENT_TYPE, "application/json")
        .body(Body::from(
            r#"{"merchant_id":"m-2","amount":500,"currency":"USD"}"#,
        ))
        .expect("build bob create");
    let res = app.clone().oneshot(bob_create).await.expect("bob create");
    assert_eq!(res.status(), StatusCode::CREATED);
    let bob_order: OrderResponse = read_json(res.into_body()).await;

    let alice_list_req = Request::builder()
        .method("GET")
        .uri("/orders")
        .header("x-user", "alice")
        .body(Body::empty())
        .expect("build alice list");
    let res = app
        .clone()
        .oneshot(alice_list_req)
        .await
        .expect("alice list");
    assert_eq!(res.status(), StatusCode::OK);
    let alice_orders: Vec<OrderResponse> = read_json(res.into_body()).await;
    assert_eq!(alice_orders.len(), 1);
    assert_eq!(alice_orders[0].id, alice_order.id);

    let bob_list_req = Request::builder()
        .method("GET")
        .uri("/orders")
        .header("x-user", "bob")
        .body(Body::empty())
        .expect("build bob list");
    let res = app.oneshot(bob_list_req).await.expect("bob list");
    assert_eq!(res.status(), StatusCode::OK);
    let bob_orders: Vec<OrderResponse> = read_json(res.into_body()).await;
    assert_eq!(bob_orders.len(), 1);
    assert_eq!(bob_orders[0].id, bob_order.id);
}

#[tokio::test]
async fn create_order_rejects_invalid_input() {
    let pool = shop::db::connect_in_memory().await.expect("in-memory db");
    let app = shop::app(pool);

    let req = Request::builder()
        .method("POST")
        .uri("/orders")
        .header("x-user", "alice")
        .header(header::CONTENT_TYPE, "application/json")
        .body(Body::from(
            r#"{"merchant_id":"m-1","amount":0,"currency":"EUR"}"#,
        ))
        .expect("build invalid request");

    let res = app.clone().oneshot(req).await.expect("handle request");
    assert_eq!(res.status(), StatusCode::BAD_REQUEST);

    let list_req = Request::builder()
        .method("GET")
        .uri("/orders")
        .header("x-user", "alice")
        .body(Body::empty())
        .expect("build list");
    let res = app.oneshot(list_req).await.expect("handle list");
    assert_eq!(res.status(), StatusCode::OK);
    let orders: Vec<OrderResponse> = read_json(res.into_body()).await;
    assert!(orders.is_empty());
}
