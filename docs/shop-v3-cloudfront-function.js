// CloudFront Function (viewer-request) for go-live option A. NOT DEPLOYED.
// Serves the new shop page at the old URLs, with no redirect hop:
//   /shop, /shop/, /shop/{handle}, /products/{handle}  ->  /akara/shop-v3/index.html
// The browser keeps the old URL; the page reads it (bridgeOldURL in the shop page).
// Attach to distribution EBWBTLYBASPTD, default behaviour, viewer-request.
// Needs the account root keys and the owner's OK. Undo = detach the function.
function handler(event) {
  var r = event.request;
  if (/^\/(shop|products)(\/[^\/.]+)?\/?$/.test(r.uri)) r.uri = '/akara/shop-v3/index.html';
  return r;
}
