import { useEffect, useState } from 'react';
import { Link } from 'react-router';
import { AppLayout } from '~/components/app-layout';
import { Card, CardContent, CardHeader, CardTitle } from '~/components/ui/card';
import { Badge } from '~/components/ui/badge';
import { apiClient } from '@/lib/api-client';
import { GitPullRequest, ExternalLink } from 'lucide-react';
import { formatDistanceToNow } from 'date-fns';

interface PullRequest {
  id: string;
  number: number;
  title: string;
  repository: {
    name: string;
    full_name: string;
  };
  status: string;
  url: string;
  created_at: string;
  has_review: boolean;
}

export default function PullRequests() {
  const [pullRequests, setPullRequests] = useState<PullRequest[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchPullRequests();
  }, []);

  const fetchPullRequests = async () => {
    try {
      // This would ideally be a separate endpoint for PRs
      const reviews = await apiClient.getReviews();
      setPullRequests(reviews);
    } catch (error) {
      console.error('Failed to fetch pull requests:', error);
    } finally {
      setLoading(false);
    }
  };

  return (
    <AppLayout>
      <div className="space-y-6">
        <div>
          <h1 className="text-3xl font-bold">Pull Requests</h1>
          <p className="text-muted-foreground">
            View all pull requests from connected repositories
          </p>
        </div>

        <Card>
          <CardHeader>
            <CardTitle>
              {pullRequests.length} {pullRequests.length === 1 ? 'Pull Request' : 'Pull Requests'}
            </CardTitle>
          </CardHeader>
          <CardContent>
            {loading ? (
              <div className="text-center py-8 text-muted-foreground">
                Loading pull requests...
              </div>
            ) : pullRequests.length === 0 ? (
              <div className="text-center py-8 text-muted-foreground">
                No pull requests found. Connect a repository to get started.
              </div>
            ) : (
              <div className="space-y-4">
                {pullRequests.map((pr) => (
                  <div
                    key={pr.id}
                    className="p-4 rounded-lg border border-border hover:bg-accent transition-colors"
                  >
                    <div className="flex items-center justify-between mb-2">
                      <div className="flex items-center gap-2">
                        <GitPullRequest className="h-4 w-4 text-muted-foreground" />
                        <span className="font-medium">
                          {pr.repository.name} #{pr.number}
                        </span>
                      </div>
                      <div className="flex items-center gap-2">
                        {pr.has_review && (
                          <Link to={`/reviews/${pr.id}`}>
                            <Badge variant="outline">View Review</Badge>
                          </Link>
                        )}
                        <a
                          href={pr.url}
                          target="_blank"
                          rel="noopener noreferrer"
                          className="text-muted-foreground hover:text-foreground"
                        >
                          <ExternalLink className="h-4 w-4" />
                        </a>
                      </div>
                    </div>
                    <p className="text-sm text-foreground mb-2">{pr.title}</p>
                    <div className="flex items-center gap-4 text-xs text-muted-foreground">
                      <span>{pr.repository.full_name}</span>
                      <span>
                        {formatDistanceToNow(new Date(pr.created_at), { addSuffix: true })}
                      </span>
                      <Badge variant="outline">{pr.status}</Badge>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </CardContent>
        </Card>
      </div>
    </AppLayout>
  );
}
