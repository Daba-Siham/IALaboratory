// src/api/authService.js
import api from "./http";

/** Normalise la réponse { success, user, token, message } */
const normalizeAuthResponse = (data) => {
  const token = data?.access_token || data?.token || null;
  const user  = data?.user || null;
  return {
    success: Boolean(token || user),
    token,
    user,
    message: data?.message || null,
  };
};

const fetchMe = async () => {
  const { data } = await api.get("/auth/me");
  return data; // structure renvoyée par ton back
};

export const login = async (credentials) => {
  const { data } = await api.post("/auth/login", credentials);
  const res = normalizeAuthResponse(data);

  if (res.token) {
    localStorage.setItem("token", res.token);
    localStorage.setItem("access_token", res.token);
  }

  // si user non fourni par /login, on va le chercher
  if (!res.user && res.token) {
    try {
      const me = await fetchMe();
      if (me) {
        res.user = me;
        localStorage.setItem("user", JSON.stringify(me));
      }
    } catch {
      // ignore
    }
  } else if (res.user) {
    localStorage.setItem("user", JSON.stringify(res.user));
  }

  // ⚠️ Vérification du status
  if (res.user?.role !== "admin" && res.user?.status !== "accepted") {
    return {
      success: false,
      user: null,
      message: "Votre compte est en attente de validation par un administrateur.",
    };
  }

  return res;
};


export const register = async (userData) => {
  const { data } = await api.post("/auth/register", userData);
  return {
    success: String(data?.status).toLowerCase() === "success",
    user: null,
    token: null,
    message: data?.message || null,
  };
};

export const verifyToken = async (token) => {
  try {
    const { data } = await api.get("/auth/me", {
      headers: { Authorization: `Bearer ${token}` },
    });
    return { valid: Boolean(data) };
  } catch {
    return { valid: false };
  }
};

export const requestPasswordReset = async (email) => {
  const { data } = await api.post("/auth/forgot", { email });
  return {
    success: true,
    message: "Si un compte existe, un code vous a été envoyé.",
    debug_code: data?.debug_code ?? null,
  };
};

export const verifyResetCode = async (_email, _code) => {
  return { success: true, message: "Code valide" };
};

export const resetPassword = async ({ code, token, new_password }) => {
  const payload = { new_password };
  if (code)  payload.code  = code;
  if (token) payload.token = token;
  const { data } = await api.post("/auth/reset", payload);
  return { success: data?.status === "ok" };
};

export const me = async () => {
  const { data } = await api.get("/auth/me");
  return data;
};

export const logout = async () => {
  localStorage.removeItem("token");
  localStorage.removeItem("access_token");
  localStorage.removeItem("user");
  return { success: true };
};

export const initDb = async () => true;

export const authService = {
  login,
  register,
  verifyToken,
  requestPasswordReset,
  verifyResetCode,
  resetPassword,
  me,
  logout,
  initDb,
};

export default authService;
