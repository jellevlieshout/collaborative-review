import { useEffect } from 'react';
import { useNavigate } from 'react-router';
import { useAuth } from '~/contexts/auth-context';
import { Card, CardContent } from '~/components/ui/card';

export default function Home() {
  const { user, loading } = useAuth();
  const navigate = useNavigate();

  useEffect(() => {
    if (!loading) {
      if (user) {
        navigate('/dashboard');
      } else {
        navigate('/login');
      }
    }
  }, [user, loading, navigate]);

  return (
    <div className="min-h-screen flex items-center justify-center bg-background">
      <Card>
        <CardContent className="py-12 px-8">
          <div className="text-center text-muted-foreground">
            Loading...
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
