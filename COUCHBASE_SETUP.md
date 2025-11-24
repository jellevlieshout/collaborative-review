# Couchbase Setup for Collaborative Review Service

## Overview

Your Couchbase database has been successfully configured with 4 scopes and 12 collections, optimized for your code review service.

## Database Structure

### Bucket: `main`

#### 📌 Scope: `users` (Authentication & User Management)

**Collection: `profiles`**
- Purpose: User profile data
- TTL: No expiry (permanent storage)
- Key pattern: `user::<uuid>`
- Sample document provided in task requirements

**Collection: `sessions`**
- Purpose: User authentication sessions
- TTL: 2 hours (dev), 4 hours (staging), 8 hours (production)
- Key pattern: `session::<uuid>`
- Document-level TTL for automatic cleanup

**Collection: `settings`**
- Purpose: User preferences and settings
- TTL: No expiry (permanent storage)
- Key pattern: Based on user_id

---

#### 📌 Scope: `content` (Domain Objects)

**Collection: `items`**
- Purpose: Main domain objects (reviews, PRs, etc.)
- TTL: No expiry (permanent storage)
- Key pattern: `item::<uuid>`

**Collection: `metadata`**
- Purpose: Secondary/frequently-changing metadata
- TTL: No expiry (permanent storage)

**Collection: `attachments`**
- Purpose: File attachments and references
- TTL: No expiry (permanent storage)
- Key pattern: `attach::<uuid>`

---

#### 📌 Scope: `transactions` (Audit & Operations)

**Collection: `events`**
- Purpose: Append-only activity log
- TTL: 30 days (dev), 90 days (staging), 365 days (production)
- Key pattern: `event::<uuid>`

**Collection: `operations`**
- Purpose: Background tasks, long-running jobs
- TTL: 1 day (dev), 7 days (default), 30 days (production)
- Key pattern: `op::<uuid>`

---

#### 📌 Scope: `system` (System Configuration)

**Collection: `config`**
- Purpose: System configuration and feature flags
- TTL: No expiry (permanent storage)

**Collection: `logs`**
- Purpose: API logs (optional)
- TTL: 1 day (dev), 7 days (default), 14 days (staging), 30 days (production)
- Key pattern: `log::<uuid>`

**Collection: `sequences`**
- Purpose: Auto-incrementing counters
- TTL: No expiry (permanent storage)

---

## Environment Configuration

The setup supports multiple environments with different resource allocations:

### Development
- RAM: 256 MB
- Replicas: 0
- Flush enabled: Yes

### Test
- RAM: 512 MB
- Replicas: 1

### Staging
- RAM: 1024 MB
- Replicas: 2
- Eviction: Full
- Compression: Active

### Production
- RAM: 4096 MB
- Replicas: 3
- Eviction: Full
- Compression: Active

---

## Accessing Couchbase

### Web Console
The Couchbase web console is available at:
- **URL**: http://localhost:8091
- **Username**: `user`
- **Password**: `password`

### Connection Details
- **Host**: `couchbase` (within containers) or `localhost` (from host)
- **Bucket**: `main`
- **Port**: 8091 (HTTP), 11210 (memcached)

---

## Configuration Files

### Main Configuration
Location: `modules/config-manager/conf/couchbase.yaml`

This file defines all buckets, scopes, and collections. Any changes to this file will be automatically detected and applied by the config-manager.

### Config Manager
The config-manager service continuously monitors the configuration and ensures all resources are created and properly configured.

---

## Next Steps

1. **Access Web Console**: Visit http://localhost:8091 to view your database structure
2. **Add API Service**: Create an API service that connects to Couchbase
3. **Add Client Library**: Use the Polytope tool to add Couchbase client to your API:
   ```
   api-add-couchbase-client
   ```
4. **Start Building**: Begin implementing your code review service logic

---

## Services Running

- ✅ **Couchbase**: Database server (port 8091)
- ✅ **Config Manager**: Continuously monitoring configuration changes

To view service status:
```bash
polytope list-containers
```

To view logs:
```bash
polytope get-container-logs --container couchbase
polytope get-container-logs --container config-manager
```

---

## Sample Document Patterns

All sample document structures are defined in your task requirements, including:
- User profiles with roles and preferences
- Sessions with TTL expiration
- Items with metadata and tags
- Events for audit logging
- Operations for background jobs
- System config and sequences
