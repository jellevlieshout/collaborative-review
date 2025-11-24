import { useEffect, useState } from 'react';
import { useParams, Link } from 'react-router';
import { AppLayout } from '~/components/app-layout';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '~/components/ui/card';
import { Button } from '~/components/ui/button';
import { Badge } from '~/components/ui/badge';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '~/components/ui/tabs';
import { Textarea } from '~/components/ui/textarea';
import { Separator } from '~/components/ui/separator';
import { Collapsible, CollapsibleContent, CollapsibleTrigger } from '~/components/ui/collapsible';
import { apiClient } from '@/lib/api-client';
import { 
  GitPullRequest, 
  Clock, 
  CheckCircle, 
  AlertTriangle,
  ChevronDown,
  ChevronUp,
  ExternalLink,
  FileCode,
  Bot,
  User,
  Send
} from 'lucide-react';
import { formatDistanceToNow } from 'date-fns';

export default function ReviewDetail() {
  const { id } = useParams();
  const [review, setReview] = useState<any>(null);
  const [aiResults, setAiResults] = useState<any>(null);
  const [timeline, setTimeline] = useState<any[]>([]);
  const [comments, setComments] = useState<any[]>([]);
  const [newComment, setNewComment] = useState('');
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    if (id) {
      fetchData();
    }
  }, [id]);

  const fetchData = async () => {
    try {
      const [reviewData, aiData, timelineData, commentsData] = await Promise.all([
        apiClient.getReview(id!),
        apiClient.getAIResults(id!).catch(() => null),
        apiClient.getReviewTimeline(id!).catch(() => []),
        apiClient.getComments(id!).catch(() => []),
      ]);

      setReview(reviewData);
      setAiResults(aiData);
      setTimeline(timelineData);
      setComments(commentsData);
    } catch (error) {
      console.error('Failed to fetch review data:', error);
    } finally {
      setLoading(false);
    }
  };

  const handleAddComment = async () => {
    if (!newComment.trim()) return;

    setSubmitting(true);
    try {
      await apiClient.addComment(id!, newComment);
      setNewComment('');
      await fetchData();
    } catch (error) {
      console.error('Failed to add comment:', error);
    } finally {
      setSubmitting(false);
    }
  };

  const handleApprove = async () => {
    try {
      await apiClient.submitReviewDecision(id!, 'approved');
      await fetchData();
    } catch (error) {
      console.error('Failed to approve review:', error);
    }
  };

  const handleRequestChanges = async () => {
    try {
      await apiClient.submitReviewDecision(id!, 'changes_requested');
      await fetchData();
    } catch (error) {
      console.error('Failed to request changes:', error);
    }
  };

  if (loading) {
    return (
      <AppLayout>
        <div className="flex items-center justify-center min-h-[400px]">
          <div className="text-muted-foreground">Loading review...</div>
        </div>
      </AppLayout>
    );
  }

  if (!review) {
    return (
      <AppLayout>
        <Card>
          <CardContent className="py-12 text-center">
            <p className="text-muted-foreground">Review not found</p>
          </CardContent>
        </Card>
      </AppLayout>
    );
  }

  return (
    <AppLayout>
      <div className="space-y-6">
        {/* Header */}
        <div>
          <div className="flex items-center gap-2 text-sm text-muted-foreground mb-2">
            <Link to="/reviews" className="hover:text-foreground">Reviews</Link>
            <span>/</span>
            <span>{review.repository?.name}</span>
            <span>/</span>
            <span>#{review.pr_number}</span>
          </div>
          <div className="flex items-start justify-between">
            <div>
              <h1 className="text-3xl font-bold mb-2">{review.title}</h1>
              <div className="flex items-center gap-4">
                <Badge>{review.status}</Badge>
                {review.severity && (
                  <Badge variant="outline">{review.severity} severity</Badge>
                )}
                <span className="text-sm text-muted-foreground">
                  {formatDistanceToNow(new Date(review.created_at), { addSuffix: true })}
                </span>
              </div>
            </div>
            <Button asChild variant="outline">
              <Link to={review.pr_url} target="_blank" rel="noopener noreferrer">
                <ExternalLink className="mr-2 h-4 w-4" />
                View on GitHub
              </Link>
            </Button>
          </div>
        </div>

        {/* Main Content */}
        <Tabs defaultValue="ai-review" className="w-full">
          <TabsList className="grid w-full grid-cols-3">
            <TabsTrigger value="ai-review">AI Review</TabsTrigger>
            <TabsTrigger value="comments">Comments ({comments.length})</TabsTrigger>
            <TabsTrigger value="timeline">Timeline</TabsTrigger>
          </TabsList>

          {/* AI Review Tab */}
          <TabsContent value="ai-review" className="space-y-4">
            {aiResults ? (
              <>
                {/* Summary */}
                <Card>
                  <CardHeader>
                    <CardTitle className="flex items-center gap-2">
                      <Bot className="h-5 w-5" />
                      AI Review Summary
                    </CardTitle>
                  </CardHeader>
                  <CardContent>
                    <p className="text-sm">{aiResults.summary}</p>
                  </CardContent>
                </Card>

                {/* Findings */}
                {aiResults.findings?.map((finding: any, index: number) => (
                  <Collapsible key={index} defaultOpen={finding.severity === 'high'}>
                    <Card>
                      <CardHeader>
                        <CollapsibleTrigger className="flex items-center justify-between w-full">
                          <div className="flex items-center gap-2">
                            <FileCode className="h-4 w-4" />
                            <CardTitle className="text-base">{finding.file}</CardTitle>
                            <Badge variant={
                              finding.severity === 'high' ? 'destructive' :
                              finding.severity === 'medium' ? 'default' :
                              'secondary'
                            }>
                              {finding.severity}
                            </Badge>
                          </div>
                          <ChevronDown className="h-4 w-4" />
                        </CollapsibleTrigger>
                      </CardHeader>
                      <CollapsibleContent>
                        <CardContent>
                          <p className="text-sm mb-4">{finding.description}</p>
                          {finding.suggestion && (
                            <div className="bg-muted p-3 rounded-md">
                              <p className="text-xs font-medium mb-2">Suggested Fix:</p>
                              <pre className="text-xs overflow-x-auto">
                                <code>{finding.suggestion}</code>
                              </pre>
                            </div>
                          )}
                          {finding.line && (
                            <p className="text-xs text-muted-foreground mt-2">
                              Line {finding.line}
                            </p>
                          )}
                        </CardContent>
                      </CollapsibleContent>
                    </Card>
                  </Collapsible>
                ))}
              </>
            ) : (
              <Card>
                <CardContent className="py-12 text-center">
                  <p className="text-muted-foreground">No AI review results available</p>
                </CardContent>
              </Card>
            )}
          </TabsContent>

          {/* Comments Tab */}
          <TabsContent value="comments" className="space-y-4">
            {/* Comment Input */}
            <Card>
              <CardHeader>
                <CardTitle className="text-base">Add Comment</CardTitle>
              </CardHeader>
              <CardContent className="space-y-4">
                <Textarea
                  placeholder="Write your review comment..."
                  value={newComment}
                  onChange={(e) => setNewComment(e.target.value)}
                  rows={4}
                />
                <div className="flex items-center justify-between">
                  <div className="flex gap-2">
                    <Button onClick={handleApprove} variant="default" size="sm">
                      <CheckCircle className="mr-2 h-4 w-4" />
                      Approve
                    </Button>
                    <Button onClick={handleRequestChanges} variant="outline" size="sm">
                      <AlertTriangle className="mr-2 h-4 w-4" />
                      Request Changes
                    </Button>
                  </div>
                  <Button onClick={handleAddComment} disabled={submitting || !newComment.trim()}>
                    <Send className="mr-2 h-4 w-4" />
                    {submitting ? 'Submitting...' : 'Submit'}
                  </Button>
                </div>
              </CardContent>
            </Card>

            {/* Comments List */}
            {comments.map((comment: any) => (
              <Card key={comment.id}>
                <CardHeader>
                  <div className="flex items-center gap-2">
                    {comment.source === 'ai' ? (
                      <Bot className="h-4 w-4 text-primary" />
                    ) : (
                      <User className="h-4 w-4 text-muted-foreground" />
                    )}
                    <span className="font-medium">{comment.author}</span>
                    <span className="text-xs text-muted-foreground">
                      {formatDistanceToNow(new Date(comment.created_at), { addSuffix: true })}
                    </span>
                  </div>
                </CardHeader>
                <CardContent>
                  <p className="text-sm">{comment.content}</p>
                </CardContent>
              </Card>
            ))}
          </TabsContent>

          {/* Timeline Tab */}
          <TabsContent value="timeline" className="space-y-4">
            <Card>
              <CardHeader>
                <CardTitle>Review Timeline</CardTitle>
                <CardDescription>Chronological history of review events</CardDescription>
              </CardHeader>
              <CardContent>
                <div className="space-y-4">
                  {timeline.map((event: any, index: number) => (
                    <div key={index} className="flex gap-4">
                      <div className="flex flex-col items-center">
                        <div className="w-8 h-8 rounded-full bg-primary/10 flex items-center justify-center">
                          {event.type === 'webhook' ? <GitPullRequest className="h-4 w-4" /> :
                           event.type === 'ai' ? <Bot className="h-4 w-4" /> :
                           <Clock className="h-4 w-4" />}
                        </div>
                        {index < timeline.length - 1 && (
                          <div className="w-0.5 h-full bg-border mt-2" />
                        )}
                      </div>
                      <div className="flex-1 pb-4">
                        <p className="font-medium">{event.title}</p>
                        <p className="text-sm text-muted-foreground">{event.description}</p>
                        <p className="text-xs text-muted-foreground mt-1">
                          {formatDistanceToNow(new Date(event.timestamp), { addSuffix: true })}
                        </p>
                      </div>
                    </div>
                  ))}
                </div>
              </CardContent>
            </Card>
          </TabsContent>
        </Tabs>
      </div>
    </AppLayout>
  );
}
