import { createContext, useContext, useEffect, useState } from "react";
import { api, getToken, setToken } from "../services/api";

const AuthContext = createContext(null);
export const useAuth = () => useContext(AuthContext);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(!!getToken());

  useEffect(() => {
    if (!getToken()) return;
    api.me().then(setUser).catch(() => setToken(null)).finally(() => setLoading(false));
  }, []);

  const finish = (res) => {
    setToken(res.token);
    setUser(res.user);
  };
  const login = async (email, password) => finish(await api.login({ email, password }));
  const register = async (name, email, password) => finish(await api.register({ name, email, password }));
  const logout = () => {
    setToken(null);
    setUser(null);
  };

  return <AuthContext.Provider value={{ user, loading, login, register, logout }}>{children}</AuthContext.Provider>;
}
