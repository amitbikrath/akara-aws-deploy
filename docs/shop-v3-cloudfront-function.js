// CloudFront Function akara-www-url-rewrite (viewer-request, www.akara.studio default behaviour only).
// = akara-admin-url-rewrite (shared with admin) + the shop v3 rule. Undo: put akara-admin-url-rewrite back on the default behaviour.
function handler(event) {
  var request = event.request;
  var uri = request.uri;

  // Root request
  if (uri === "/") {
    request.uri = "/index.html";
    return request;
  }

  // Shop v3 (2026-12-09): the new shop page answers the old shop URLs, with no redirect hop.
  // /shop, /shop/, /shop/{handle}, /products, /products/{handle}. The page reads the URL itself.
  if (/^\/(shop|products)(\/[^\/.]+)?\/?$/.test(uri)) {
    request.uri = "/akara/shop-v3/index.html";
    return request;
  }

  // Map /content/* to assets object keys without the /content prefix.
  if (uri.indexOf("/content/") === 0) {
    request.uri = uri.substring("/content".length);
    return request;
  }

  // Don't rewrite other asset/static/API paths.
  if (
    uri.indexOf("/_next/") === 0 ||
    uri.indexOf("/api/") === 0 ||
    uri.indexOf("/favicon") === 0 ||
    uri.indexOf("/images/") === 0
  ) {
    return request;
  }

  // If route has no file extension, serve static HTML file
  if (uri.indexOf(".") === -1) {
    request.uri = uri + ".html";
  }

  return request;
}
