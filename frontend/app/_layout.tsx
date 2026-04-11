import { Stack } from 'expo-router';
import { AuthProvider } from '../contexts/AuthContext';
import { ProtectedRoute } from '../components/ProtectedRoute';

export default function RootLayout() {
  return (
    <AuthProvider>
      <ProtectedRoute>
        <Stack screenOptions={{ headerShown: false }}>
          <Stack.Screen name="index" />
          <Stack.Screen name="auth-callback" />
          <Stack.Screen name="home" />
          <Stack.Screen name="ask" />
          <Stack.Screen name="history" />
          <Stack.Screen name="profile" />
          <Stack.Screen name="conversation/[id]" />
        </Stack>
      </ProtectedRoute>
    </AuthProvider>
  );
}
