import { useEffect, useState } from 'react';
import { Link } from 'react-router';
import { AppLayout } from '~/components/app-layout';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '~/components/ui/card';
import { Button } from '~/components/ui/button';
import { Badge } from '~/components/ui/badge';
import { Switch } from '~/components/ui/switch';
import { apiClient } from '@/lib/api-client';
import { Github, FolderGit2, ExternalLink, Settings } from 'lucide-react';

interface Repository {
  id: string;
  name: string;
  full_name: string;
  description?: string;
  url: string;
  ai_review_enabled: boolean;
  active_prs: number;
}

export default function Repositories() {
  const [repositories, setRepositories] = useState<Repository[]>([]);
  const [loading, setLoading] = useState(true);
  const [connecting, setConnecting] = useState(false);

  useEffect(() => {
    fetchRepositories();
  }, []);

  const fetchRepositories = async () => {
    try {
      const repos = await apiClient.getRepositories();
      setRepositories(repos);
    } catch (error) {
      console.error('Failed to fetch repositories:', error);
    } finally {
      setLoading(false);
    }
  };

  const handleConnectGitHub = async () => {
    setConnecting(true);
    // In a real implementation, this would redirect to GitHub OAuth
    // For now, we'll simulate the connection
    const githubAuthUrl = `https://github.com/login/oauth/authorize?client_id=YOUR_CLIENT_ID&scope=repo`;
    window.location.href = githubAuthUrl;
  };

  const handleToggleAI = async (repoId: string, enabled: boolean) => {
    try {
      await apiClient.toggleRepositoryAI(repoId, enabled);
      setRepositories(repos =>
        repos.map(repo =>
          repo.id === repoId ? { ...repo, ai_review_enabled: enabled } : repo
        )
      );
    } catch (error) {
      console.error('Failed to toggle AI review:', error);
    }
  };

  return (
    <AppLayout>
      <div className="space-y-6">
        {/* Header */}
        <div className="flex items-center justify-between">
          <div>
            <h1 className="text-3xl font-bold">Repositories</h1>
            <p className="text-muted-foreground">
              Manage your connected repositories
            </p>
          </div>
          <Button onClick={handleConnectGitHub} disabled={connecting}>
            <Github className="mr-2 h-4 w-4" />
            {connecting ? 'Connecting...' : 'Connect GitHub'}
          </Button>
        </div>

        {/* Repositories List */}
        {loading ? (
          <Card>
            <CardContent className="py-8">
              <div className="text-center text-muted-foreground">
                Loading repositories...
              </div>
            </CardContent>
          </Card>
        ) : repositories.length === 0 ? (
          <Card>
            <CardContent className="py-12">
              <div className="text-center">
                <FolderGit2 className="mx-auto h-12 w-12 text-muted-foreground mb-4" />
                <h3 className="text-lg font-medium mb-2">No repositories connected</h3>
                <p className="text-muted-foreground mb-6">
                  Connect your GitHub account to start reviewing pull requests with AI
                </p>
                <Button onClick={handleConnectGitHub}>
                  <Github className="mr-2 h-4 w-4" />
                  Connect GitHub
                </Button>
              </div>
            </CardContent>
          </Card>
        ) : (
          <div className="grid gap-4">
            {repositories.map((repo) => (
              <Card key={repo.id}>
                <CardHeader>
                  <div className="flex items-start justify-between">
                    <div className="flex-1">
                      <div className="flex items-center gap-2 mb-2">
                        <FolderGit2 className="h-5 w-5 text-muted-foreground" />
                        <CardTitle className="text-lg">{repo.name}</CardTitle>
                        {repo.ai_review_enabled && (
                          <Badge variant="default">AI Enabled</Badge>
                        )}
                      </div>
                      <CardDescription className="text-sm">
                        {repo.full_name}
                      </CardDescription>
                      {repo.description && (
                        <p className="text-sm text-muted-foreground mt-2">
                          {repo.description}
                        </p>
                      )}
                    </div>
                    <Link to={repo.url} target="_blank" rel="noopener noreferrer">
                      <Button variant="ghost" size="icon">
                        <ExternalLink className="h-4 w-4" />
                      </Button>
                    </Link>
                  </div>
                </CardHeader>
                <CardContent>
                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-6">
                      <div className="text-sm">
                        <span className="font-medium">{repo.active_prs}</span>
                        <span className="text-muted-foreground ml-1">Active PRs</span>
                      </div>
                      <div className="flex items-center gap-2">
                        <Switch
                          checked={repo.ai_review_enabled}
                          onCheckedChange={(checked) => handleToggleAI(repo.id, checked)}
                          aria-label="Enable AI review"
                        />
                        <span className="text-sm text-muted-foreground">
                          AI Review
                        </span>
                      </div>
                    </div>
                    <Button asChild variant="outline" size="sm">
                      <Link to={`/repositories/${repo.id}`}>
                        <Settings className="mr-2 h-4 w-4" />
                        Settings
                      </Link>
                    </Button>
                  </div>
                </CardContent>
              </Card>
            ))}
          </div>
        )}
      </div>
    </AppLayout>
  );
}
