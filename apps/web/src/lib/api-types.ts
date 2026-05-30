/**
 * Run `npm run generate-api-types` with API running to refresh from OpenAPI.
 * Placeholder types for offline development.
 */
export type paths = {
  "/health": { get: { responses: { 200: { content: { "application/json": { status: string } } } } } };
  "/analyze": { post: { requestBody: { content: { "application/json": unknown } } } };
};
