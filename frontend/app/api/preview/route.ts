export const dynamic = "force-dynamic";
export function GET() {
  const enabled = process.env.FRESHERFLOW_DEMO === "1" && process.env.DEMO_SECRET;
  return Response.json(enabled ? { token: `demo.${process.env.DEMO_SECRET}` } : {}, {
    status: enabled ? 200 : 404,
    headers: { "Cache-Control": "no-store" },
  });
}
