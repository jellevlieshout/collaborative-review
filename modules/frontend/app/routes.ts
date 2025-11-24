import { type RouteConfig, index, route } from "@react-router/dev/routes";

export default [
  index("routes/home.tsx"),
  route("login", "routes/login.tsx"),
  route("register", "routes/register.tsx"),
  route("forgot-password", "routes/forgot-password.tsx"),
  route("dashboard", "routes/dashboard.tsx"),
  route("pull-requests", "routes/pull-requests.tsx"),
  route("reviews", "routes/reviews.tsx"),
  route("reviews/:id", "routes/reviews.$id.tsx"),
  route("repositories", "routes/repositories.tsx"),
  route("settings", "routes/settings.tsx"),
] satisfies RouteConfig;
