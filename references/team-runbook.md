# VP Engineering Team Runbook

This runbook provides operational playbooks for common scenarios VPs of Engineering face when running the EAA product teams.

## Operational Playbooks

### Playbook 1: Team Member Resigns

**Immediate Actions (Day 1):**
- [ ] Schedule exit interview with departing engineer
- [ ] Document their responsibilities and current work
- [ ] Identify critical knowledge areas
- [ ] Review access permissions (will need to revoke on last day)

**Short-term (Week 1):**
- [ ] Distribute work to remaining team members
- [ ] Identify critical knowledge gaps
- [ ] Schedule knowledge transfer sessions
- [ ] Update on-call rotation
- [ ] Notify stakeholders of transition plan

**Medium-term (Weeks 2-4):**
- [ ] Conduct exit interview (gather honest feedback)
- [ ] Assess if backfill is needed
- [ ] If hiring: write job description, post role
- [ ] If not hiring: redistribute responsibilities permanently
- [ ] Document lessons learned (why did they leave?)

**Questions to Explore:**
- Was this preventable? (comp, culture, growth opportunities)
- Is this part of a trend? (multiple resignations = red flag)
- What systems are at risk? (knowledge silos, SPOF)

---

### Playbook 2: Major Production Incident

**During the Incident (Real-time):**
- [ ] Verify incident commander is assigned
- [ ] Join war room (Slack/Zoom) if SEV1 or SEV2
- [ ] Ensure communication lead is updating stakeholders
- [ ] Remove blockers (escalate to infrastructure team, approve emergency changes)
- [ ] Monitor team well-being (don't burn out engineers)
- [ ] Make key decisions if team is stuck

**Post-Incident (24-48 hours):**
- [ ] Schedule blameless post-mortem
- [ ] Invite all key participants
- [ ] Review timeline and root cause analysis
- [ ] Document action items with owners and deadlines
- [ ] Communicate findings to executives and stakeholders

**Follow-up (Week 1-2):**
- [ ] Track progress on action items
- [ ] Identify if this is a systemic issue
- [ ] Consider if architectural changes are needed
- [ ] Update runbooks and monitoring
- [ ] Recognize team members who responded well

**Preventive Measures:**
- Schedule "chaos engineering" exercises
- Review incident trends quarterly
- Invest in observability and testing
- Ensure runbooks are up-to-date

---

### Playbook 3: Feature Delayed or At Risk

**Assess the Situation:**
- Why is it delayed? (scope creep, dependency, underestimated, blockers)
- How far behind are we? (days, weeks, months)
- What's the business impact of delay? (revenue, customer commitments, strategic)

**Mitigation Options:**

**Option A: Descope**
- Identify MVP vs. nice-to-have features
- Ship core functionality first, iterate later
- Communicate new scope to stakeholders

**Option B: Add Resources**
- Reassign engineers from lower-priority work
- Hire contractors for short-term boost
- Risk: adding people may slow down initially (onboarding overhead)

**Option C: Extend Timeline**
- Renegotiate deadline with stakeholders
- Provide clear new date with buffer
- Explain why original estimate was wrong (learning opportunity)

**Option D: Cancel or Defer**
- If business context changed, may no longer be needed
- Redirect resources to higher-priority work
- Document decision rationale

**Communication Plan:**
- Alert stakeholders early (don't surprise them)
- Explain what happened and why
- Propose mitigation options with trade-offs
- Get alignment on path forward
- Provide regular updates on recovery plan

---

### Playbook 4: Cross-Team Dependency Conflict

**Scenario:** Team A needs a feature from Team B, but Team B has other priorities.

**Resolution Process:**

**Step 1: Gather Facts**
- What exactly does Team A need?
- When do they need it?
- What's Team B's current roadmap?
- What's the business priority of both efforts?

**Step 2: Explore Solutions**
- **Option A:** Team B prioritizes Team A's request
  - Pro: Unblocks Team A
  - Con: Delays Team B's roadmap
- **Option B:** Team A builds a workaround
  - Pro: Team B stays on plan
  - Con: May create technical debt
- **Option C:** Teams collaborate
  - Team A provides design, Team B reviews/approves
  - Teams pair program to accelerate
  - Pro: Shared ownership
  - Con: Context switching for both teams

**Step 3: Make the Call**
Use priority matrix:
- If Team A's work is **higher business priority**, Team B should help
- If Team B's work is **higher business priority**, Team A should find workaround
- If **equal priority**, split the work (pair programming, Team A contributes code)

**Step 4: Document and Communicate**
- Send decision to both teams with rationale
- Update roadmaps and timelines
- Track as a dependency in project management tool
- Schedule sync meetings to ensure alignment

**Prevent Future Conflicts:**
- Quarterly roadmap alignment across teams
- Architectural review process to identify dependencies early
- Shared component ownership model
- Internal API governance

---

### Playbook 5: Code Quality Declining

**Warning Signs:**
- Increasing bug count in production
- Longer time to add features (code is hard to change)
- More incidents traced to code defects
- Developers afraid to touch certain modules
- Decreasing test coverage

**Root Cause Analysis:**
- Is the team under too much pressure (shipping too fast)?
- Are there insufficient code review standards?
- Is there lack of automated testing?
- Is technical debt out of control?

**Action Plan:**

**Immediate (Week 1):**
- [ ] Mandate automated tests for all new code
- [ ] Add quality gates to CI/CD (block merge if tests fail)
- [ ] Require 2 reviewers for critical paths
- [ ] Slow down feature work to focus on quality

**Short-term (Month 1):**
- [ ] Schedule "bug bash" week (whole team fixes bugs)
- [ ] Increase code review rigor (use checklist)
- [ ] Add linting and static analysis tools
- [ ] Conduct architecture review of problem areas

**Medium-term (Quarter):**
- [ ] Dedicate 20% of sprints to technical debt
- [ ] Refactor the riskiest modules
- [ ] Improve test coverage to >80%
- [ ] Introduce quality metrics and track trends

**Cultural Changes:**
- Celebrate quality improvements, not just feature velocity
- Recognize engineers who write excellent tests
- Make quality everyone's responsibility
- Blameless post-mortems for bugs (learn, don't punish)

---

### Playbook 6: Team Morale is Low

**Warning Signs:**
- Engagement survey scores dropping
- Increased absenteeism or sick days
- Engineers working late/weekends regularly
- Complaints about "too many meetings"
- Lack of participation in team activities

**Diagnose the Problem:**
Conduct 1-on-1s with each team member and ask:
- What's working well?
- What's frustrating you?
- Do you feel supported?
- What would make your work better?

**Common Root Causes:**
- **Overwork/Burnout:** Too much on-call, unrealistic deadlines, no downtime
- **Lack of Impact:** Feeling like work doesn't matter, features getting cut
- **Poor Communication:** Unclear priorities, frequent changes, lack of context
- **Insufficient Growth:** No learning opportunities, stuck in same role
- **Team Dynamics:** Conflicts, lack of trust, poor collaboration

**Interventions by Root Cause:**

**If Burnout:**
- Reduce sprint commitments
- Add more engineers or contractors
- Enforce no-work weekends and vacations
- Rotate on-call duties more frequently

**If Lack of Impact:**
- Connect work to customer outcomes (show usage metrics)
- Involve team in roadmap planning
- Celebrate shipped features with demos
- Gather customer feedback and share with team

**If Poor Communication:**
- Weekly team sync with clear priorities
- Document decisions and share context
- Reduce surprise changes
- Open office hours for questions

**If Insufficient Growth:**
- Create learning budget for courses/conferences
- Assign stretch projects
- Provide mentorship opportunities
- Define career ladder with promotion criteria

**If Team Dynamics:**
- Team building activities
- Facilitated retrospectives
- Conflict resolution (mediate if needed)
- Re-establish team norms and values

**Track Progress:**
- Pulse surveys (monthly quick check-ins)
- Retrospectives (what improved, what didn't)
- Engagement scores (quarterly)

---

### Playbook 7: Hiring Pipeline is Slow

**Warning Signs:**
- Open roles for >3 months
- Low number of qualified candidates
- High offer rejection rate
- Losing candidates to competitors

**Diagnose Bottlenecks:**
- **Top of Funnel:** Not enough applicants?
- **Screening:** Taking too long to review resumes?
- **Interviews:** Scheduling delays or too many rounds?
- **Offers:** Salary not competitive or slow approvals?

**Fixes by Bottleneck:**

**Top of Funnel:**
- Improve job posting (clear requirements, compelling pitch)
- Post to more channels (LinkedIn, HN, niche communities)
- Employee referral bonuses
- Attend conferences and meetups
- Partner with recruiting agencies

**Screening:**
- Designate team member as "recruiting lead"
- Block time for resume reviews (don't let it slip)
- Use scorecard to evaluate quickly

**Interviews:**
- Reduce rounds (max 3-4 interviews)
- Batch interview days (don't drag it out)
- Flexible interview times (evenings, weekends for candidates)
- Train interviewers on what to evaluate

**Offers:**
- Benchmark salaries (use Levels.fyi, Radford)
- Get offer approval before final round (don't delay)
- Sell the role (growth, impact, culture, tech stack)
- Move fast (same-day or next-day offers)

**Strategic Investments:**
- Build employer brand (blog posts, open-source, speaking)
- Create talent pipeline (stay in touch with past candidates)
- Hire interns and convert to full-time
- Diversity recruiting (expand candidate pool)

---

### Playbook 8: New Technology Evaluation

**Scenario:** Team wants to adopt a new technology (language, framework, database, etc.)

**Evaluation Framework:**

**Step 1: Understand the "Why"**
- What problem does it solve?
- What are we currently using, and why is it insufficient?
- Is this solving a real problem or "resume-driven development"?

**Step 2: Assess Maturity**
- Is the technology production-ready? (stable, documented)
- Is there a strong community? (active maintenance, plugins)
- Are there case studies from similar companies?

**Step 3: Evaluate Technical Fit**
- Does it integrate with our existing stack?
- What's the learning curve for the team?
- What's the operational overhead (new infra, monitoring, etc.)?
- Can we hire for it?

**Step 4: Prototype**
- Build a small proof-of-concept
- Measure performance, developer experience, operational complexity
- Compare to current solution

**Step 5: Make Decision**

**Approve if:**
- Significant improvement over current solution
- Low risk to adopt (gradual rollout possible)
- Team has capacity to learn and maintain
- Aligns with company technology strategy

**Reject if:**
- Marginal benefit
- High risk or complexity
- Team lacks expertise and time
- Diverges from standard stack (increases operational burden)

**If approved:**
- Start with one small project (pilot)
- Document best practices and patterns
- Train team through pair programming or workshops
- Evaluate after 3 months: keep or revert

**If rejected:**
- Explain reasoning to team
- Offer alternative solutions or improvements to current tools
- Revisit in 6-12 months if context changes

---

### Playbook 9: Balancing Innovation vs. Maintenance

**The Dilemma:**
Engineering wants to experiment with new tech or build innovative features, but there's also a backlog of bugs, tech debt, and operational work.

**The 70-20-10 Rule:**
- **70% Planned Roadmap:** Committed features, customer requests, strategic initiatives
- **20% Technical Investment:** Debt, refactoring, tooling, platform improvements
- **10% Innovation:** Experiments, hack days, learning

**Adjust Based on Context:**

**Startup/Growth Mode (80-15-5):**
- Focus on shipping features fast
- Accept some debt
- Limited innovation bandwidth

**Mature Product (60-25-15):**
- More investment in stability and quality
- Pay down accumulated debt
- Encourage innovation

**Post-Incident/Stability Crisis (50-40-10):**
- Slow down feature work
- Major investment in reliability and debt
- Pause innovation until stable

**Tactics to Enable Innovation:**

**1. Hack Days/Weeks:**
- Quarterly or bi-annual
- Engineers can work on anything (even if not on roadmap)
- Demo at the end, best projects get prioritized

**2. 20% Time:**
- Engineers can spend 1 day per week on learning or side projects
- Must align with company goals
- Report out monthly on progress

**3. Tech Debt Sprints:**
- Dedicate entire sprint to debt and tooling
- Once per quarter
- Engineers propose and vote on what to fix

**4. Innovation Budget:**
- Allocate % of budget for experimental tools, cloud credits, courses
- Requires proposal and approval
- Demo results or learnings

**Metrics to Track:**
- % of time on features vs. debt vs. innovation
- Debt ratio (growing or shrinking?)
- Engineer satisfaction with innovation opportunities

---

### Playbook 10: Multi-Team Feature Launch

**Scenario:** Shipping a feature that requires coordination across Frontend, Backend, MPOP, Connectors, and Infra teams.

**Pre-Launch (4-6 weeks before):**

**Week 1-2: Planning**
- [ ] Create cross-team project doc (owners, milestones, dependencies)
- [ ] Identify integration points and contracts (APIs, schemas, protocols)
- [ ] Schedule bi-weekly sync meetings
- [ ] Set up shared Slack channel for coordination
- [ ] Agree on timeline and launch date

**Week 3-4: Development**
- [ ] Each team works on their component
- [ ] Weekly demo of progress
- [ ] Flag blockers early in sync meetings
- [ ] Start integration testing in staging environment

**Week 5-6: Testing & Hardening**
- [ ] End-to-end testing with all components integrated
- [ ] Load testing to ensure scalability
- [ ] Security review (especially for new APIs or protocols)
- [ ] Fix bugs and edge cases
- [ ] Update documentation and runbooks

**Launch Week:**

**Day -2: Final Prep**
- [ ] Final QA sign-off
- [ ] Deployment plan reviewed and approved
- [ ] Feature flags configured for gradual rollout
- [ ] Monitoring and alerts in place
- [ ] Rollback plan documented
- [ ] On-call engineers identified

**Day 0: Launch**
- [ ] Deploy to 5% of traffic (canary)
- [ ] Monitor metrics (errors, latency, success rate)
- [ ] If healthy, gradually increase to 25%, 50%, 100%
- [ ] Watch customer feedback channels
- [ ] War room on standby for first 24 hours

**Day +1-7: Post-Launch**
- [ ] Monitor metrics daily
- [ ] Respond to customer feedback
- [ ] Fix minor issues quickly
- [ ] Celebrate success with team

**Day +14: Retrospective**
- [ ] What went well?
- [ ] What could be improved?
- [ ] Lessons learned for next multi-team launch

**Key Success Factors:**
- **Clear ownership:** Every component has a DRI (Directly Responsible Individual)
- **Over-communicate:** More updates = fewer surprises
- **Test early, test often:** Integration testing from week 3, not week 6
- **Feature flags:** Ability to roll back without redeploying code
- **Celebrate together:** Recognize all teams, not just the most visible one

---

## EAA-Specific Scenarios

### Scenario A: Connector Upgrade Coordination

**Challenge:** Connectors run on customer premises. Upgrades must be coordinated to avoid breaking production.

**Upgrade Strategy:**

**Pre-Upgrade (2 weeks before):**
- [ ] Test upgrade path in lab environment
- [ ] Verify backward compatibility (can new connector talk to old MPOP?)
- [ ] Prepare rollback instructions
- [ ] Notify customers of upcoming upgrade window
- [ ] Schedule upgrade for low-traffic period

**Upgrade Execution:**
- [ ] Roll out to internal test connectors first
- [ ] Monitor for 24 hours
- [ ] Roll out to 10% of customers (beta group)
- [ ] Monitor for 48 hours
- [ ] If healthy, roll out to all customers over 2 weeks

**Rollback Plan:**
- [ ] Document exact steps to revert to previous version
- [ ] Keep old packages available
- [ ] Ensure MPOP can handle both old and new connectors

**Post-Upgrade:**
- [ ] Monitor error rates and support tickets
- [ ] Conduct post-mortem if issues arise
- [ ] Update upgrade runbook with lessons learned

---

### Scenario B: MPOP/DPOP Multi-Region Deployment

**Challenge:** Deploying changes across multiple POPs (US, EU, APAC) without causing regional outages.

**Deployment Strategy:**

**Stage 1: Canary (Single POP)**
- Deploy to US-West-1 (smallest POP)
- Monitor for 24 hours
- Metrics: error rate, latency, customer complaints

**Stage 2: Regional Rollout**
- Deploy to remaining US POPs
- Monitor for 48 hours

**Stage 3: Global Rollout**
- Deploy to EU POPs
- Monitor for 24 hours
- Deploy to APAC POPs
- Monitor for 24 hours

**Rollback Strategy:**
- Each POP can be rolled back independently
- Use DNS/load balancer to route traffic away from problematic POP
- Incident commander makes call to continue or abort

**Key Metrics to Watch:**
- HTTP error rate (target: <1%)
- Latency P99 (target: <200ms)
- WebSocket connection drops
- Customer support tickets

---

### Scenario C: Mortylang Policy Engine Update

**Challenge:** Policy engine changes can affect access decisions. Must be extremely careful to not lock users out.

**Safety Measures:**

**1. Extensive Testing:**
- Unit tests for all policy scenarios
- Integration tests with real SAML flows
- Load testing to ensure performance
- Shadow mode: run new engine alongside old, compare results

**2. Gradual Rollout:**
- Enable for internal test tenant first
- Monitor access logs for denials (are they expected?)
- Enable for 5% of customers (low-risk tenants)
- Increase gradually over 2 weeks

**3. Emergency Rollback:**
- Feature flag to switch back to old engine instantly
- DRI on-call 24/7 during rollout
- Customer support trained to recognize symptoms

**4. Monitoring:**
- Alert on spike in denials
- Alert on policy evaluation errors
- Dashboard showing old vs. new engine comparison

---

This runbook is a living document. Update it with lessons learned from real incidents and operational experiences.
