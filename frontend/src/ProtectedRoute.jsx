
import { Navigate, Outlet } from "react-router-dom";
import { getToken } from "./services/api";

function ProtectedRoute() {
  const token = getToken();

  return token ? <Outlet /> : <Navigate to="/login" replace />;
}

export default ProtectedRoute;
