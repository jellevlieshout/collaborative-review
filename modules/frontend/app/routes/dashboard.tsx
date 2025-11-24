import { useEffect, useState } from 'react';
import { Link } from 'react-router';
import { AppLayout } from '~/components/app-layout';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '~/components/ui/card';
import { Badge } from '~/components/ui/badge';
import { Button } from '~/components/ui/button';
import { apiClient } from '@/lib/api-client';
import { GitPullRequest, Clock, CheckCircle, AlertCircle, ArrowRight } from 'lucide-react';
import { formatDistanceToNow } from 'date-fns';

interface Review {
  id: string;
  pr_number: number;
  title: string;
  repository: {
    name: string;
    full_name: string;
  };
  status: string;
  created_at: string;
  ai_review_status?: string;
  severity?: string;
}

export default function Dashboard() {
  const [recentReviews, setRecentReviews] = useState<Review[]>([]);
  const [stats, setStats] = useState({
    pending: 0,
    in_progress: 0,
    completed: 0,
    total: 0,
  });
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const fetchData = async () => {
      try {
        const reviews = await apiClient.getReviews();
        setRecentReviews(reviews.slice(0, 10));
        
        // Calculate stats
        const stats = reviews.reduce((acc: any, review: Review) => {
          acc.total++;
          if (review.status === 'pending') acc.pending++;
          else if (review.status === 'in_progress') acc.in_progress++;
          else if (review.status === 'completed') acc.completed++;
          return acc;
        }, { pending: 0, in_progress: 0, completed: 0, total: 0 });
        
        setStats(stats);
      } catch (error) {
        console.error('Failed to fetch dashboard data:', error);
      } finally {
        setLoading(false);
      }
    };

    fetchData();
  }, []);

  const getStatusBadge = (status: string) => {
    const variants: Record<string, { variant: any; icon: any }> = {
      pending: { variant: 'secondary', icon: Clock },
      in_progress: { variant: 'default', icon: GitPullRequest },
      completed: { variant: 'success', icon: CheckCircle },
      failed: { variant: 'destructive', icon: AlertCircle },
    };

    const config = variants[status] || variants.pending;
    const Icon = config.icon;

    return (
      <Badge variant={config.variant as any} className="flex items-center gap-1">
        <Icon className="h-3 w-3" />
        {status.replace('_', ' ')}
      </Badge>
    );
  };

  const getSeverityColor = (severity?: string) => {
    if (!severity) return 'default';
    const colors: Record<string, string> = {
      low: 'secondary',
      medium: 'default',
      high: 'destructive',
    };
    return colors[severity] || 'default';
  };

  return (
    <AppLayout>
      <div className="space-y-6">
        {/* Header */}
        <div>
          <h1 className="text-3xl font-bold">Dashboard</h1>
          <p className="text-muted-foreground">
            Overview of your code review activity
          </p>
        </div>

        {/* Stats Cards */}
        <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
          <Card>
            <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
              <CardTitle className="text-sm font-medium">Total Reviews</CardTitle>
              <GitPullRequest className="h-4 w-4 text-muted-foreground" />
            </CardHeader>
            <CardContent>
              <div className="text-2xl font-bold">{stats.total}</div>
            </CardContent>
          </Card>

          <Card>
            <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
              <CardTitle className="text-sm font-medium">Pending</CardTitle>
              <Clock className="h-4 w-4 text-muted-foreground" />
            </CardHeader>
            <CardContent>
              <div className="text-2xl font-bold">{stats.pending}</div>
            </CardContent>
          </Card>

          <Card>
            <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
              <CardTitle className="text-sm font-medium">In Progress</CardTitle>
              <GitPullRequest className="h-4 w-4 text-muted-foreground" />
            </CardHeader>
            <CardContent>
              <div className="text-2xl font-bold">{stats.in_progress}</div>
            </CardContent>
          </Card>

          <Card>
            <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
              <CardTitle className="text-sm font-medium">Completed</CardTitle>
              <CheckCircle className="h-4 w-4 text-muted-foreground" />
            </CardHeader>
            <CardContent>
              <div className="text-2xl font-bold">{stats.completed}</div>
            </CardContent>
          </Card>
        </div>

        {/* Recent Reviews */}
        <Card>
          <CardHeader>
            <div className="flex items-center justify-between">
              <div>
                <CardTitle>Recent Reviews</CardTitle>
                <CardDescription>Latest pull request reviews</CardDescription>
              </div>
              <Button asChild variant="outline" size="sm">
                <Link to="/reviews">
                  View All
                  <ArrowRight className="ml-2 h-4 w-4" />
                </Link>
              </Button>
            </div>
          </CardHeader>
          <CardContent>
            {loading ? (
              <div className="text-center py-8 text-muted-foreground">
                Loading reviews...
              </div>
            ) : recentReviews.length === 0 ? (
              <div className="text-center py-8 text-muted-foreground">
                No reviews yet. Connect a repository to get started.
              </div>
            ) : (
              <div className="space-y-4">
                {recentReviews.map((review) => (
                  <Link
                    key={review.id}
                    to={`/reviews/${review.id}`}
                    className="block p-4 rounded-lg border border-border hover:bg-accent transition-colors"
                  >
                    <div className="flex items-center justify-between mb-2">
                      <div className="flex items-center gap-2">
                        <GitPullRequest className="h-4 w-4 text-muted-foreground" />
                        <span className="font-medium">
                          {review.repository.name} #{review.pr_number}
                        </span>
                      </div>
                      {getStatusBadge(review.status)}
                    </div>
                    <p className="text-sm text-foreground mb-2">{review.title}</p>
                    <div className="flex items-center gap-4 text-xs text-muted-foreground">
                      <span>{review.repository.full_name}</span>
                      <span>
                        {formatDistanceToNow(new Date(review.created_at), { addSuffix: true })}
                      </span>
                      {review.severity && (
                        <Badge variant={getSeverityColor(review.severity) as any} className="text-xs">
                          {review.severity}
                        </Badge>
                      )}
                    </div>
                  </Link>
                ))}
              </div>
            )}
          </CardContent>
        </Card>
      </div>
    </AppLayout>
  );
}
