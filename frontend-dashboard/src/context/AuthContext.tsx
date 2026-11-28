import React, { createContext, useContext, useState } from 'react';
import { User } from '../types';

interface AuthContextType {
  user: User | null;
  token: string | null;
  isAuthenticated: boolean;
  login: (email: string, pass: string) => Promise<boolean>;
  logout: () => void;
  error: string | null;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [user, setUser] = useState<User | null>(() => {
    const saved = localStorage.getItem('apex_sec_auth');
    if (saved) {
      try {
        return JSON.parse(saved);
      } catch {
        return null;
      }
    }
    // If explicitly logged out or fresh without token, user is null
    const hasToken = localStorage.getItem('apex_sec_token');
    if (hasToken) {
      return {
        id: 'usr_001',
        name: 'Alex Rivera',
        email: 'alex.rivera@apexsec.corp',
        role: 'SECURITY_LEAD',
      };
    }
    return null;
  });

  const [token, setToken] = useState<string | null>(() => {
    return localStorage.getItem('apex_sec_token') || null;
  });

  const [error, setError] = useState<string | null>(null);

  const login = async (email: string, pass: string): Promise<boolean> => {
    setError(null);
    await new Promise((r) => setTimeout(r, 400));

    if (!email || !pass) {
      setError('Email and password are required.');
      return false;
    }

    if (pass.length < 6) {
      setError('Password must be at least 6 characters.');
      return false;
    }

    // Explicit bad-credential check
    if (email === 'invalid@apexsec.corp' || pass === 'wrongpassword') {
      setError('Invalid corporate credentials. Authentication denied.');
      return false;
    }

    const newUser: User = {
      id: 'usr_' + Date.now().toString().slice(-4),
      name: email.split('@')[0].replace('.', ' ').replace(/\b\w/g, (l) => l.toUpperCase()),
      email,
      role: 'SECURITY_LEAD',
    };
    const fakeToken = `apex_jwt_token_${btoa(email)}_${Date.now()}`;

    setUser(newUser);
    setToken(fakeToken);
    localStorage.setItem('apex_sec_auth', JSON.stringify(newUser));
    localStorage.setItem('apex_sec_token', fakeToken);
    return true;
  };

  const logout = () => {
    setUser(null);
    setToken(null);
    localStorage.removeItem('apex_sec_auth');
    localStorage.removeItem('apex_sec_token');
  };

  return (
    <AuthContext.Provider
      value={{
        user,
        token,
        isAuthenticated: !!user && !!token,
        login,
        logout,
        error,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
};

export const useAuth = () => {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth must be used within AuthProvider');
  return ctx;
};
