import React from 'react';
import { useNavigate, useLocation, Link } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { LogOut, Inbox, User as UserIcon, Shield } from 'lucide-react';

interface LayoutProps {
  children: React.ReactNode;
}

export default function Layout({ children }: LayoutProps) {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();

  const handleLogout = () => {
    logout();
    navigate('/login');
  };

  const pathnames = location.pathname.split('/').filter((x) => x);

  return (
    <div className="app-layout">
      {/* Sidebar */}
      <aside className="sidebar glass-panel">
        <div className="sidebar-brand">
          <Shield size={24} className="brand-icon" />
          <span className="brand-text">DFE Engine</span>
        </div>

        <nav className="sidebar-nav">
          <Link 
            to="/" 
            className={`nav-item ${location.pathname === '/' ? 'active' : ''}`}
          >
            <Inbox size={20} />
            <span>Bandeja</span>
          </Link>
        </nav>

        <div className="sidebar-footer">
          <div className="user-profile">
            <div className="user-avatar">
              <UserIcon size={18} />
            </div>
            <div className="user-info">
              <span className="user-name">{user?.username || 'Usuario'}</span>
              <span className="user-role">
                {user?.roles?.join(', ') || 'Sin Rol'}
              </span>
            </div>
          </div>
          <button onClick={handleLogout} className="btn-logout" title="Cerrar sesión">
            <LogOut size={20} />
          </button>
        </div>
      </aside>

      {/* Main Content Area */}
      <div className="main-area">
        {/* Top Navbar / Header */}
        <header className="main-header glass-panel">
          <div className="breadcrumbs">
            <Link to="/">Inicio</Link>
            {pathnames.map((name, index) => {
              const routeTo = `/${pathnames.slice(0, index + 1).join('/')}`;
              const isLast = index === pathnames.length - 1;
              const displayName = name === 'contenedores' ? 'Contenedores' : name;
              return (
                <React.Fragment key={name}>
                  <span className="separator">/</span>
                  {isLast ? (
                    <span className="current">{displayName}</span>
                  ) : (
                    <Link to={routeTo}>{displayName}</Link>
                  )}
                </React.Fragment>
              );
            })}
          </div>
        </header>

        {/* Content Body */}
        <main className="content-body">
          {children}
        </main>
      </div>
    </div>
  );
}
