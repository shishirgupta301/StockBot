/** @type {import('next').MiddlewareConfig} */
// Step 10: Auth middleware — redirects unauthenticated users to login
export const config = {
  matcher: ["/((?!api|auth|_next/static|_next/image|favicon.ico).*)"],
};

export function middleware(request) {
  const token = request.cookies.get("access_token");

  // Allow home page and auth pages without token
  if (request.nextUrl.pathname === "/") {
    if (token) {
      return Response.redirect(new URL("/dashboard", request.url));
    }
    return;
  }

  if (request.nextUrl.pathname.startsWith("/auth")) {
    if (token) {
      return Response.redirect(new URL("/dashboard", request.url));
    }
    return;
  }

  // Protect all other pages — redirect to login if no token
  if (!token) {
    return Response.redirect(new URL("/auth/login", request.url));
  }
}
