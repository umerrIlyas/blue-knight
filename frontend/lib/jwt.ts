export interface TokenIdentity {
  userId: number;
  orgId: number;
}

/** Decode the (unverified) JWT payload client-side, just to show who's signed in. */
export function decodeToken(token: string): TokenIdentity | null {
  try {
    const part = token.split(".")[1];
    if (!part) return null;
    const padded = part.replace(/-/g, "+").replace(/_/g, "/").padEnd(
      part.length + ((4 - (part.length % 4)) % 4),
      "=",
    );
    const payload = JSON.parse(atob(padded));
    if (typeof payload.user_id === "number" && typeof payload.org_id === "number") {
      return { userId: payload.user_id, orgId: payload.org_id };
    }
    return null;
  } catch {
    return null;
  }
}
