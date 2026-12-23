// The owner's name in any form: "Amit Rath", "amit.rath@", "amitrath", "Amit Bikrath", "amit%2Erath".
// One pattern for check-site.mjs (files) and shop-preflight.mjs (live Shopify pages).
export const OWNER_NAME = /\bamit(?:[\s._-]|&nbsp;|%20|%2E)*(?:bik)?rath/i;
