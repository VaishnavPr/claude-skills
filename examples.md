# Address PR Comments - Examples

## Basic Usage

### Example 1: Address All Robo Reviewer Comments

```
User: /address-pr-comments https://git.source.akamai.com/projects/EAA/repos/mgmt-apps/pull-requests/3870

Claude:
📋 Step 1/9: Parsing PR URL...
✅ Project: EAA, Repo: mgmt-apps, PR: #3870

📋 Step 2/9: Fetching PR details...
✅ PR Title: BWVONE-46565 return is_regex field in response
✅ Source branch: BWVONE-46565-application-location-rewrite-without-exact-url-match
✅ Target branch: releasefeature/deloitte-features

📋 Step 3/9: Extracting review comments...
✅ Found 5 comments from Robo Reviewer

📊 Review Comment Summary:
   🚨 Critical: 0 issues
   ⚠️ High: 1 issue  
   💡 Suggestions: 4 items

📋 Step 4/9: Analyzing comments...
Priority items to address:
1. Update stale docstring in create_rule_setting (line 418)
2. Use tuple unpacking in delete_rule_setting for readability
3. Add raise statement after exception logging

📋 Step 5/9: Checking out source branch...
✅ Switched to BWVONE-46565-application-location-rewrite-without-exact-url-match

📋 Step 6/9: Making code changes...
   ✅ Fixed adminmgr/service/rule.py
      - Updated docstring in create_rule_setting
      - Refactored delete_rule_setting with tuple unpacking  
      - Added raise after exception logging

📋 Step 7/9: Reviewing changes...
✅ Changes verified:
   adminmgr/service/rule.py | 17 +++++++++--------
   1 file changed, 9 insertions(+), 8 deletions(-)

📋 Step 8/9: Creating commit...
✅ Commit: 43245c512 - BWVONE-46565: Address review comments

📋 Step 9/9: Pushing to source branch...
✅ Successfully pushed to origin/BWVONE-46565-application-location-rewrite-without-exact-url-match

🎉 Done! PR #3870 has been automatically updated.

🔗 View changes: https://git.source.akamai.com/projects/EAA/repos/mgmt-apps/pull-requests/3870/commits
```

---

### Example 2: Address Only Critical Issues

```
User: /address-pr-comments https://git.source.akamai.com/projects/EAA/repos/backend/pull-requests/456 "only critical and high priority"

Claude:
📋 Analyzing PR #456...
✅ Found 12 comments

📊 Review Comment Summary:
   🚨 Critical: 2 issues (SQL injection, authentication bypass)
   ⚠️ High: 3 issues (error handling, validation)
   💡 Medium: 5 suggestions
   📝 Low: 2 style suggestions

ℹ️ Filtering for critical and high priority only...

📋 Addressing 5 critical/high priority issues:

1. 🚨 SQL injection in query builder (line 234)
   ✅ Fixed: Using parameterized queries

2. 🚨 Authentication bypass in admin endpoint (line 567)
   ✅ Fixed: Added permission check

3. ⚠️ Missing error handling in API call (line 123)
   ✅ Fixed: Added try-catch with proper error response

4. ⚠️ Missing input validation (line 345)
   ✅ Fixed: Added input sanitization

5. ⚠️ Race condition in concurrent access (line 789)
   ✅ Fixed: Added locking mechanism

✅ Created commit: abc123def
✅ Pushed to source branch: feature/security-improvements

ℹ️ Skipped 7 low/medium priority suggestions (can address in follow-up)
```

---

### Example 3: Human Reviewer Comments

```
User: /address-pr-comments https://git.source.akamai.com/projects/EAA/repos/service/pull-requests/789

Claude:
📋 Analyzing PR #789...
✅ Found 6 comments

📊 Comment Breakdown:
   - Sarah (Senior Engineer): 3 comments
   - Robo Reviewer: 2 comments
   - John (Team Lead): 1 comment

Priority comments to address:

1. Sarah (line 45 in auth.py):
   "This function should handle OAuth refresh tokens. Current implementation only handles initial tokens."
   ✅ Added refresh token handling

2. Sarah (line 123 in middleware.py):
   "Missing rate limiting. We should prevent abuse here."
   ✅ Added rate limiting with Redis

3. John (line 234 in config.py):
   "Hard-coded timeout is problematic. Make this configurable."
   ✅ Moved to environment variable

4. Robo Reviewer (line 67 in utils.py):
   "Use tuple unpacking for better readability"
   ✅ Refactored with tuple unpacking

5. Sarah (general comment):
   "Can we add unit tests for the new OAuth flow?"
   
   ⚠️ Question for you: This requires new test files. Should I:
   1. Create comprehensive unit tests now (20-30 mins)
   2. Create basic smoke tests (5 mins)
   3. Skip and create a TODO comment

   What would you prefer?
```

---

### Example 4: No Actionable Comments

```
User: /address-pr-comments https://git.source.akamai.com/projects/EAA/repos/ui/pull-requests/222

Claude:
📋 Analyzing PR #222...
✅ Found 4 comments

📊 Comment Analysis:
   - 2 approvals ("LGTM")
   - 1 question (awaiting author response)
   - 1 "Thank you" comment

ℹ️ No code changes needed!

All comments are either:
- Approvals
- Questions for the PR author
- General discussion

The PR looks ready to merge. 🎉
```

---

### Example 5: Mixed Comments with Decisions

```
User: /address-pr-comments https://git.source.akamai.com/projects/EAA/repos/auth-service/pull-requests/333

Claude:
📋 Analyzing PR #333...
✅ Found 10 comments

📊 Review Summary:
   🚨 Critical: 1 (memory leak)
   ⚠️ High: 2 (thread safety, validation)
   💡 Medium: 4 (refactoring, naming)
   📝 Low: 3 (style, comments)

📋 Addressing critical and high priority items:

1. 🚨 Memory leak in connection pool (line 156)
   ✅ Fixed: Added proper cleanup in finally block

2. ⚠️ Thread safety issue in cache update (line 234)
   ✅ Fixed: Added synchronization lock

3. ⚠️ Missing validation for user input (line 89)
   ✅ Fixed: Added schema validation

📋 Medium priority items:

4. 💡 Extract helper method for repeated logic (lines 300-350)
   
   ⚠️ This is a significant refactoring. The suggested change would:
   - Create a new utility module
   - Refactor 3 different functions
   - Update 12 call sites
   
   Should I:
   1. Proceed with the refactoring (est. 30 mins)
   2. Create a separate issue/TODO for this
   3. Skip for now

   Recommendation: Create a TODO since this is a non-blocking improvement.

User: Create a TODO for now

Claude:
✅ Added TODO comment at line 300:
   # TODO: Refactor repeated pattern into helper method
   # See PR #333 review comment - extract connection retry logic

✅ Skipped remaining 3 low-priority style suggestions

📋 Summary:
   ✅ Fixed: 3 critical/high priority issues
   📝 TODO: 1 refactoring task for follow-up
   ⏭️ Skipped: 6 style/low-priority suggestions

✅ Commit created: def456abc
✅ Pushed to source branch: feature/cache-improvements

🔗 View PR: https://git.source.akamai.com/projects/EAA/repos/auth-service/pull-requests/333/commits
```

---

### Example 6: Branch Protection Error

```
User: /address-pr-comments https://git.source.akamai.com/projects/EAA/repos/platform/pull-requests/555

Claude:
📋 Analyzing PR #555...
✅ Found 8 comments
✅ Made 5 code changes

📋 Attempting to push...

❌ Push failed: Branch 'releasefeature/platform-v2' is protected

The target branch can only be modified through pull requests.

Options:
1. I can create a new branch with the fixes and create a PR to merge into the source branch
2. You can grant me push permissions
3. Manual merge needed

Would you like me to create a new PR with the fixes?

User: Yes, create a new PR

Claude:
✅ Created branch: sumeetg/PR-555-review-fixes
✅ Pushed fixes to new branch
✅ Creating PR...

📝 New PR Created: #556
   From: sumeetg/PR-555-review-fixes
   To: releasefeature/platform-v2
   Title: Address review comments from PR #555
   
🔗 View PR: https://git.source.akamai.com/projects/EAA/repos/platform/pull-requests/556

Once PR #556 is merged, the changes will flow into PR #555.
```

---

### Example 7: Multiple Files Changed

```
User: /address-pr-comments https://git.source.akamai.com/projects/EAA/repos/api/pull-requests/678

Claude:
📋 Analyzing PR #678...
✅ Found 15 comments across 5 files

📊 Files affected:
   - api/handlers/user.py (4 comments)
   - api/models/user.py (3 comments)
   - api/services/auth.py (5 comments)
   - api/tests/test_user.py (2 comments)
   - api/utils/validation.py (1 comment)

📋 Making changes:

api/handlers/user.py:
   ✅ Added error handling for edge cases
   ✅ Fixed async/await usage
   ✅ Added input validation
   ✅ Updated docstring

api/models/user.py:
   ✅ Fixed database field type
   ✅ Added index for performance
   ✅ Updated relationship definition

api/services/auth.py:
   ✅ Fixed token expiration logic
   ✅ Added refresh token support
   ✅ Improved error messages
   ✅ Added rate limiting
   ✅ Fixed security vulnerability

api/tests/test_user.py:
   ✅ Added missing test cases
   ✅ Fixed async test syntax

api/utils/validation.py:
   ✅ Added email validation regex

📊 Summary:
   Files changed: 5
   Total changes: 15 fixes
   Lines changed: +87 -42

✅ Commit: 789ghi012 - "Address comprehensive review feedback"
✅ Pushed to: feature/user-management-v2

🔗 View changes: https://git.source.akamai.com/projects/EAA/repos/api/pull-requests/678/commits
```

---

## Advanced Usage

### Custom Filter Patterns

```bash
# Security issues only
/address-pr-comments <URL> "security issues only"

# Performance related
/address-pr-comments <URL> "performance and optimization comments"

# Exclude style suggestions
/address-pr-comments <URL> "skip style and formatting suggestions"

# Specific reviewer
/address-pr-comments <URL> "only address John's comments"

# Specific file
/address-pr-comments <URL> "only changes to auth.py"
```

### Dry Run Mode

```bash
/address-pr-comments <URL> --dry-run
```

Shows what would be changed without actually committing.

---

## Integration with Workflow

### 1. After Initial PR Submission
```
Developer creates PR → Robo Reviewer comments → /address-pr-comments <URL> → PR updated
```

### 2. Iterative Review Cycle
```
Round 1: /address-pr-comments <URL> "critical only"
Round 2: /address-pr-comments <URL> "remaining suggestions"
```

### 3. Before Merge
```
Final cleanup: /address-pr-comments <URL> "polish and style"
```

---

## Best Practices

1. **Review the summary** before automatic push
2. **Start with critical issues** first
3. **Group related changes** in single commit
4. **Add context** in commit messages
5. **Verify tests pass** after changes
6. **Communicate** with reviewers about major changes

---

## Common Patterns Addressed

✅ **Docstring fixes** - Update outdated documentation  
✅ **Refactoring** - Tuple unpacking, better naming  
✅ **Error handling** - Add try-catch, re-raise exceptions  
✅ **Validation** - Input sanitization, type checking  
✅ **Security** - Fix injections, add authentication  
✅ **Performance** - Fix N+1 queries, add caching  
✅ **Testing** - Add missing test cases  
✅ **Code quality** - Remove dead code, improve readability  

---

## Tips

- Start with `/address-pr-comments <URL>` for automatic handling
- Add filters if you want selective changes
- Review the proposed changes before they're pushed
- Use for iterative improvement of PRs
- Combine with other skills like `/simplify` for comprehensive cleanup
