
import {
  createContext,
  useContext,
  useEffect,
  useState,
} from "react";

import {
  getToken,
  getUser,
  saveAuth,
  loginUser,
  registerUser,
  getCurrentUser,
  logout as clearAuth,
} from "../services/api";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(() => getUser());
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    async function verifyUser() {
      if (!getToken()) {
        setLoading(false);
        return;
      }

      try {
        const currentUser = await getCurrentUser();
        saveAuth(getToken(), currentUser);
        setUser(currentUser);
      } catch {
        clearAuth();
        setUser(null);
      } finally {
        setLoading(false);
      }
    }

    verifyUser();
  }, []);

  async function login(email, password) {
    const data = await loginUser(email, password);
    setUser(data.user);
    return data;
  }

  async function register(name, email, password, role) {
    return registerUser(name, email, password, role);
  }

  function logout() {
    clearAuth();
    setUser(null);
  }

  const value = {
    user,
    loading,
    isAuthenticated: Boolean(user && getToken()),
    role: user?.role || null,
    login,
    register,
    logout,
  };

  return (
    <AuthContext.Provider value={value}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const context = useContext(AuthContext);

  if (!context) {
    throw new Error("useAuth must be used inside AuthProvider");
  }

  return context;
}
