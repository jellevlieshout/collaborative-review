import { useEffect, useState } from 'react';
import { Link } from 'react-router';
import { AppLayout } from '~/components/app-layout';
import { Card, CardContent, CardHeader, CardTitle } from '~/components/ui/card';
import { Button } from '~/components/ui/button';
import { Badge } from '~/components/ui/badge';
import { Input } from '~/components/ui/input';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '~/components/ui/select';
import { apiClient } from '@/lib/api-client';
import { GitPullRequest, Clock, CheckCircle, AlertCircle, Filter, Search } from 'lucide-react';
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
  reviewer_type: 'ai' | 'human' | 'both';
  severity?: string;
}

export default function Reviews() {
  const [reviews, setReviews] = useState<Review[]>([]);
  const [filteredReviews, setFilteredReviews] = useState<Review[]>([]);
  const [loading, setLoading] = useState(true);
  const [searchQuery, setSearchQuery] = useState('');
  const [statusFilter, setStatusFilter] = useState<string>('all');
  const [reviewerFilter, setReviewerFilter] = useState<string>('all');
  const [severityFilter, setSeverityFilter] = useState<string>('all');

  useEffect(() => {
    fetchReviews();
  }, []);

  useEffect(() => {
    applyFilters();
  }, [reviews, searchQuery, statusFilter, reviewerFilter, severityFilter]);

  const fetchReviews = async () => {
    try {
      const response = await apiClient.getReviews();
      // API returns { reviews: [...] }
      const reviewsData = response.reviews || [];
      // Transform API data to match frontend interface
      const transformedReviews = reviewsData.map((review: any) => ({
        id: review.id,
        pr_number: review.pr_number || 0,
        title: review.title || 'Untitled Review',
        repository: {
          name: review.repo_id || 'Unknown',
          full_name: review.repo_id || 'Unknown Repository'
        },
        status: review.status || 'pending',
        created_at: review.created_at,
        reviewer_type: 'both' as const, // Default since API doesn't return this
        severity: review.overall_risk || undefined
      }));
      setReviews(transformedReviews);
    } catch (error) {
      console.error('Failed to fetch reviews:', error);
    } finally {
      setLoading(false);
    }
  };

  const applyFilters = () => {
    let filtered = [...reviews];

    // Search filter
    if (searchQuery) {
      filtered = filtered.filter(
        (review) =>
          review.title.toLowerCase().includes(searchQuery.toLowerCase()) ||
          review.repository.name.toLowerCase().includes(searchQuery.toLowerCase())
      );
    }

    // Status filter
    if (statusFilter !== 'all') {
      filtered = filtered.filter((review) => review.status === statusFilter);
    }

    // Reviewer filter
    if (reviewerFilter !== 'all') {
      filtered = filtered.filter((review) => review.reviewer_type === reviewerFilter);
    }

    // Severity filter
    if (severityFilter !== 'all') {
      filtered = filtered.filter((review) => review.severity === severityFilter);
    }

    setFilteredReviews(filtered);
  };

  const getStatusBadge = (status: string) => {
    const variants: Record<string, { variant: any; icon: any; label: string }> = {
      pending: { variant: 'secondary', icon: Clock, label: 'Pending' },
      in_progress: { variant: 'default', icon: GitPullRequest, label: 'In Progress' },
      completed: { variant: 'success', icon: CheckCircle, label: 'Completed' },
      failed: { variant: 'destructive', icon: AlertCircle, label: 'Failed' },
    };

    const config = variants[status] || variants.pending;
    const Icon = config.icon;

    return (
      <Badge variant={config.variant as any} className="flex items-center gap-1">
        <Icon className="h-3 w-3" />
        {config.label}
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
          <h1 className="text-3xl font-bold">Reviews</h1>
          <p className="text-muted-foreground">
            View and manage all pull request reviews
          </p>
        </div>

        {/* Filters */}
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Filter className="h-5 w-5" />
              Filters
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
              {/* Search */}
              <div className="relative">
                <Search className="absolute left-3 top-3 h-4 w-4 text-muted-foreground" />
                <Input
                  placeholder="Search reviews..."
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  className="pl-9"
                />
              </div>

              {/* Status Filter */}
              <Select value={statusFilter} onValueChange={setStatusFilter}>
                <SelectTrigger>
                  <SelectValue placeholder="Status" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="all">All Statuses</SelectItem>
                  <SelectItem value="pending">Pending</SelectItem>
                  <SelectItem value="in_progress">In Progress</SelectItem>
                  <SelectItem value="completed">Completed</SelectItem>
                  <SelectItem value="failed">Failed</SelectItem>
                </SelectContent>
              </Select>

              {/* Reviewer Filter */}
              <Select value={reviewerFilter} onValueChange={setReviewerFilter}>
                <SelectTrigger>
                  <SelectValue placeholder="Reviewer" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="all">All Reviewers</SelectItem>
                  <SelectItem value="ai">AI Only</SelectItem>
                  <SelectItem value="human">Human Only</SelectItem>
                  <SelectItem value="both">Both</SelectItem>
                </SelectContent>
              </Select>

              {/* Severity Filter */}
              <Select value={severityFilter} onValueChange={setSeverityFilter}>
                <SelectTrigger>
                  <SelectValue placeholder="Severity" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="all">All Severities</SelectItem>
                  <SelectItem value="low">Low</SelectItem>
                  <SelectItem value="medium">Medium</SelectItem>
                  <SelectItem value="high">High</SelectItem>
                </SelectContent>
              </Select>
            </div>
          </CardContent>
        </Card>

        {/* Reviews List */}
        <Card>
          <CardHeader>
            <CardTitle>
              {filteredReviews.length} {filteredReviews.length === 1 ? 'Review' : 'Reviews'}
            </CardTitle>
          </CardHeader>
          <CardContent>
            {loading ? (
              <div className="text-center py-8 text-muted-foreground">
                Loading reviews...
              </div>
            ) : filteredReviews.length === 0 ? (
              <div className="text-center py-8 text-muted-foreground">
                No reviews found matching your filters.
              </div>
            ) : (
              <div className="space-y-4">
                {filteredReviews.map((review) => (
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
                      <div className="flex items-center gap-2">
                        {review.severity && (
                          <Badge variant={getSeverityColor(review.severity) as any} className="text-xs">
                            {review.severity}
                          </Badge>
                        )}
                        {getStatusBadge(review.status)}
                      </div>
                    </div>
                    <p className="text-sm text-foreground mb-2">{review.title}</p>
                    <div className="flex items-center gap-4 text-xs text-muted-foreground">
                      <span>{review.repository.full_name}</span>
                      <span>
                        {formatDistanceToNow(new Date(review.created_at), { addSuffix: true })}
                      </span>
                      <Badge variant="outline" className="text-xs">
                        {review.reviewer_type === 'both' ? 'AI + Human' : review.reviewer_type.toUpperCase()}
                      </Badge>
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
