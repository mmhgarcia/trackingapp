import { Routes, Route } from 'react-router-dom';
import { AuthProvider } from './context/AuthContext';
import Login from './pages/Login';
import Bandeja from './pages/Bandeja';
import DetalleContenedor from './pages/DetalleContenedor';
import ProtectedRoute from './components/ProtectedRoute';

function App() {
  return (
    <AuthProvider>
      <Routes>
        <Route path="/login" element={<Login />} />
        
        <Route 
          path="/" 
          element={
            <ProtectedRoute>
              <Bandeja />
            </ProtectedRoute>
          } 
        />
        
        <Route 
          path="/contenedores/:id" 
          element={
            <ProtectedRoute>
              <DetalleContenedor />
            </ProtectedRoute>
          } 
        />
      </Routes>
    </AuthProvider>
  );
}

export default App;
