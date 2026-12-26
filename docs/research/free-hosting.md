# Where the app, its database and its logins can run for free

Researched 2026-12-26 for issue #55, from vendor documentation and price lists. Nothing was signed up for, deployed or measured. Prices are in USD, before tax. **Unverified** marks anything no primary source confirmed; **inferred** marks a conclusion drawn from general docs.

## Answer

Run the frontend and Python API on AWS (CloudFront Free plan, S3, Lambda), the app database on Neon Free (Postgres, Frankfurt), and the logins in Amazon Cognito. Keep Databricks Free Edition for the pipeline only. **Expected cost: $0.00 a month, at most a few cents.**

There is one weakness: AWS has no hard spending cap for this stack. If a guaranteed stop matters more than staying on AWS, use the runner-up, Vercel Hobby with Neon, which stops instead of billing.

Databricks Apps cannot host the demo. Visitors would need a Databricks login, and the app stops after 24 hours.

## Comparison

### App hosts

| Host | Free limits | Cold start or sleep | Expires? | Card | Terraform | Spending cap |
|---|---|---|---|---|---|---|
| **AWS Lambda** | 1M requests and 400,000 GB-s a month [A1]; 6 MB request and response, 250 MB unzipped package [A2] | Cold start under 100 ms to over 1 s [A3] | No, while on the paid account plan [A4][A5] | Not needed to sign up for most new customers [A6]; needed for the paid plan (inferred) | Yes, official | **No hard cap.** Reserved concurrency limits the rate [A7] |
| **AWS CloudFront Free plan** | 1M requests, 100 GB, WAF, plus 5 GB of S3 credit [A8] | None | No end date stated | As above | Yes, `aws_pricingplanmanager_subscription`, tier `FREE` [A9] | Yes: no overage charges. AWS may slow delivery after sustained excess [A8] |
| **Vercel Hobby** (Python/ASGI) | 1M invocations, 4 CPU-hours, 360 GB-hours of memory, 100 GB transfer [V1]; 4.5 MB request body, 500 MB Python bundle [V2] | Has cold starts [V3]; no Python figure published | No. Personal or non-commercial use only [V4] | Unverified | Yes, partner provider [T] | **Yes.** Hobby cannot buy extra usage [V5]; the feature can pause for up to 30 days [V1] |
| **Google Cloud Run** | 2M requests, 180,000 vCPU-s, 360,000 GiB-s a month [G1]; discount calculated at Tier 1 prices [G2] | Scales to zero [G3] | No end date found | Yes [G1] | Yes (provider not rechecked) | **Yes, but not instant.** A spend-cap budget pauses new requests; overshoot is billed [G4] |
| **Cloudflare Workers** (Python) | 100,000 requests a day, **10 ms CPU per request**, 128 MB [C1]; FastAPI supported [C2] | Memory snapshots reduce it [C3] | No | Unverified | Yes, partner provider [T] | Free plan stops at its limits (inferred); paid plan has an approximate limit [C4] |
| **Render** | 750 instance hours a month [R1] | Sleeps after 15 min; **about 1 minute to wake** [R1] | Web service no; **Postgres expires after 30 days** [R1] | Optional: without one, services suspend instead of billing [R1] | Yes, official [R2] | Yes, by adding no card |
| **Railway Free** | $5 of usage a month, 3 services, 0.5 GB RAM each, 0.5 GB volume [W1] | Sleeps after 5–10 min without outbound traffic [W1] | Plan no; the first 30 days are a separate trial [W1] | No [W1] | Community provider only [T] | Yes: services stop when the $5 is used [W1] |
| **Fly.io Free** | $5 of usage a month with a card [F1] | Autostop is configurable | No | Yes, for the monthly $5 [F1] | Provider last released in 2023 [T] | **No.** Above $5 the whole month is billed from the first cent [F1] |
| **Koyeb Free** | One instance: 512 MB, 0.1 vCPU; Frankfurt or Washington [K1] | Scales to zero after 1 hour idle [K1] | None stated | Yes, with a temporary $29 hold [K2] | Partner provider [T] | Unverified |
| **Databricks Apps** | 3 apps [D1] | Must be restarted by hand or by a job | **Stops 24 h after start or deploy** [D1] | No (inferred) | Yes, `databricks_app` | Yes: a quota, not a bill [D1] |

### Databases

| Database | Free limits | Idle behaviour | Expires? | Card | Terraform | Spending cap |
|---|---|---|---|---|---|---|
| **Neon Free** (Postgres) | 1 GB storage, 100 CU-hours, 5 GB transfer per project a month [N1] | Suspends after 5 min, wakes in a few hundred ms [N2] | **Permanent plan** [N3] | **No** [N3] | Official provider, still beta [N4] | **Yes.** Compute suspends until next month; no data is deleted [N3] |
| **Aurora DSQL** (Postgres-compatible) | 100,000 DPUs and 1 GB a month [Q1] | Bills only active use [Q1]; resume time unverified | Not time-limited in the price list (inferred) [Q2] | AWS account | Yes, `aws_dsql_cluster` | No. Beyond free, Frankfurt costs $0.0000095 per DPU and $0.45 per GB-month [Q2] |
| **DynamoDB** (not relational) | 25 GB, 25 read and 25 write units, provisioned mode [Q3] | None | Not time-limited (inferred) | AWS account | Yes | Provisioned mode throttles, which limits throughput cost |
| **Supabase Free** (Postgres and Auth) | 500 MB, 5 GB egress, 50,000 monthly users [S1] | **Project pauses after about 7 days of low activity**, restored by hand [S2] | No | Unverified | Official provider, beta [S3] | Yes (inferred): no overage on Free |
| **Azure SQL free offer** | 100,000 vCore-s, 32 GB [Z1] | Auto-pauses | No: lifetime of the subscription [Z1] | Unverified | Documented [Z1] | Yes, `AutoPause` at the limit [Z1] |
| **Cloudflare D1** (SQLite) | 5M rows read and 100,000 written a day, 5 GB [C5] | None stated | No [C5] | Unverified | Yes [T] | Daily limits |
| **Lakebase on Free Edition** | One project [D1]; storage limit not published | Scales to zero [D1] | Same risks as Free Edition | No (inferred) | Yes, `databricks_postgres_project` | Quota, not a bill |

### Logins

| Option | Free limit | Notes |
|---|---|---|
| **Cognito** Lite or Essentials | 10,000 monthly active users, does not expire [L1] | Default email limit is 50 a day [L2]. Admin-created demo users need no email. Terraform support is official. Avoid the Plus tier: it has no free tier [L1] |
| **Neon Managed Better Auth** | 60,000 monthly users per project [N1] | Users live in the same database [N5]. Quick starts target JavaScript frameworks; use from FastAPI is unverified |
| **Supabase Auth** | 50,000 monthly users [S1] | Shares the 7-day pause |
| Own password table | No service limit | The app must own hashing, sessions and lockout |

## Can visitors open a Databricks App?

No. "You can't make Databricks apps public. Anonymous access and bypassing single sign-on (SSO) are not supported" [D2]. Every visitor would need a Databricks identity, and Free Edition has no SSO or SCIM to bring one in [D1]. A daily job could restart the app, but that does not solve the login.

Lakebase can be reached from outside with a Postgres password or a one-hour OAuth token [D3][D4]. It would still tie the demo's logins and import history to a workspace whose compute can shut off for a day or a month [D1]. It adds nothing that Neon lacks here.

## Can an outside app call the Free Edition APIs?

**Very likely yes, but test it.** No page states it for Free Edition, and none lists it as blocked [D1].

- A workspace admin can create a service principal and its OAuth secret from workspace settings, without the account console that Free Edition lacks [D5][D6].
- That secret is exchanged for one-hour tokens and can be limited to scopes such as `sql` [D6].
- The SQL Statement Execution API returns up to 25 MiB inline [D7]. The Files API uploads up to 5 GiB per file, and that endpoint is marked Public Preview [D8].
- **Credentials expire.** On accounts created since 2026-12-17, a secret or personal token created without a lifetime lasts 14 days. Existing accounts follow on 2027-03-15, when the OAuth secret maximum also drops to one year. Credentials unused for 90 days are removed [D6][D9].
- Restricted outbound access applies to Databricks compute [D1], not to inbound API calls (inferred).
- The quota is not published as a number. Going over it stops compute for the rest of the day, or in extreme cases the month [D1].

A serverless warehouse typically starts in 2 to 6 seconds, and its auto-stop default is 10 minutes [D10][D11]. One live query per page view would add that wait and use up the quota. **Copy the finished gold aggregates into Postgres after each pipeline run and serve the dashboard from there.** The demo then stays up while Databricks is off. Only new imports wait.

Test before building on it: create the service principal, run one `SELECT` through the SQL API and upload one file to a volume, both from outside Databricks.

## What S3 costs at our size

The repo's `synthetic/` folder is 1.2 MB. The existing copy job uses `eu-north-1` (Stockholm). At a generous 1 GB, 1,000 writes and 10,000 reads a month:

| Item | Rate in eu-north-1 [P1] | Monthly |
|---|---|---|
| Storage, 1 GB | $0.023 per GB | $0.023 |
| Writes and lists, 1,000 | $0.005 per 1,000 | $0.005 |
| Reads, 10,000 | $0.004 per 10,000 | $0.004 |
| **Total** | | **about $0.03** |

Frankfurt is slightly dearer: $0.0245 per GB, $0.0054 per 1,000 writes and $0.0043 per 10,000 reads [P2]. The CloudFront Free plan's 5 GB credit offsets the storage part anywhere in the account, not the requests [A8]. The first 100 GB a month of transfer from AWS to the internet is free [P3], which covers Databricks reading the bucket.

## Recommended stack

| Part | Service | Expected monthly cost |
|---|---|---|
| Frontend, CDN, WAF | S3 behind the CloudFront Free plan | $0 |
| API | FastAPI on Lambda (Arm, 512 MB), function URL behind CloudFront | $0 |
| App database | Neon Free, `aws-eu-central-1` [N6] | $0 |
| Logins | Cognito Essentials, users created by an admin | $0 |
| Uploads | Browser to S3 through a presigned URL | $0.00–0.03 |
| App secrets | SSM Parameter Store, standard parameters (no charge [A10]) | $0 |
| Pipeline | Databricks Free Edition | $0 |
| **Total** | | **$0.00–0.03** |

A custom domain is extra; its price was not checked. The CloudFront address is free.

Why this one:

- It extends the existing S3 base, and every part has a Terraform provider.
- Nothing pauses for days. The slow first visit is one Lambda start plus one Neon wake, a few seconds at worst (estimate, not measured).
- Neon is full Postgres with row-level security [N7], a useful second barrier between organizations. DSQL's docs show no row-level security (unverified), limit a transaction to 3,000 changed rows and have no temporary tables [Q4].

How far the free limits reach:

- 400,000 GB-s at 512 MB is about 222 hours of API execution a month.
- 100 CU-hours at the smallest 0.25 CU is 400 hours awake, about 13 hours a day. **A keep-alive ping would break this**: a full month needs about 182 CU-hours.

Design rules that follow:

1. Upload files straight to S3, because Lambda takes at most 6 MB per request [A2].
2. Do not add API Gateway. Its free tier lasts 12 months and is for new customers only [A11]. Lambda function URLs avoid it.
3. If CloudFront signs requests to the function URL, the browser must send a SHA-256 hash of each POST or PUT body, and the user's token cannot travel unchanged in `Authorization` [A12]. Use a cookie or another header.
4. Connect to Neon with a role that does not bypass row-level security.

### Limiting the AWS bill

AWS Budgets refreshes up to three times a day, 8–12 hours apart [A13]. Its actions can apply an IAM policy or target EC2 and RDS instances [A14]. Neither is a hard stop. Use these together:

- A low reserved concurrency on the function; the setting is free [A7]. With 2 instances of 512 MB running nonstop all month, compute costs about **$29** at the Frankfurt Arm rate of $0.0000133334 per GB-s [P4]; with 5, about $81. Request charges ($0.20 per million) come on top.
- A WAF rate rule. Requests blocked by WAF do not count against the CloudFront allowance [A8].
- A CloudWatch alarm on invocations that sets concurrency to 0. Ten alarm metrics are free [A15].
- A $1 budget alert as a backstop.

## Runner-up

**Vercel Hobby + Neon Free, with logins in Cognito or in the app: $0.00 a month.** FastAPI runs as a Vercel Function [V6], and going over the limits stops the app instead of billing. S3 stays as the landing bucket.

It comes second because it moves the app off the AWS base, allows only personal or non-commercial use, and lets Vercel remove Hobby projects at its discretion [V4]. It is a good fallback: the API and database code stay the same.

Cloud Run with Neon is a credible third choice if containers or Google's spend caps become important. It needs a card and adds a second cloud.

## What would break the recommendation

- **The AWS account is on the Free account plan.** That plan closes after 6 months or when credits run out, and AWS deletes the content 90 days later [A5]. Check this first. The stack needs the paid account plan, where the always-free limits still apply.
- **A hard zero-cost guarantee is required.** Choose the runner-up.
- **The project becomes commercial.** Databricks Free Edition forbids it [D1], and so does Vercel Hobby.
- **The outside API test fails.** Then Databricks must pull from S3 on a schedule and push results out. Outbound access is limited to trusted domains, so writing to Neon from Databricks may fail; writing results to S3 is safer, since the current job already reaches S3.
- **Free Edition is suspended or deleted for inactivity** [D1]. The dashboard keeps working from Postgres; imports stop.
- **Steady traffic keeps Neon awake over 13 hours a day**, or data passes 1 GB. Paid Neon is $0.106 per CU-hour and $0.35 per GB-month with no minimum fee [N1]. DSQL is the other way out.
- **Vendors change free tiers.** Recheck this page before the build starts.

## Still unverified

1. Service principal and token access to the SQL and Files APIs on Free Edition.
2. The size of the Free Edition daily quota, and its Lakebase storage limit.
3. The AWS account's plan type, and its Lambda concurrency quota. New accounts start with reduced quotas [A2], which may restrict what can be reserved.
4. Combined cold start of Lambda, FastAPI and Neon.
5. Whether Vercel, Cloudflare, Supabase and Azure ask for a card.

## Changes from the earlier Free Edition note

Rechecked against [D1], updated 2026-12-23. Unchanged: 3 apps with a 24-hour stop, one Lakebase project, one 2X-Small warehouse, 5 concurrent job tasks, one active pipeline per type, no account console, no commercial use. New since that note, or not covered there: the 14-day default credential lifetime, and the ban on public apps.

## Sources

AWS

- [A1] https://aws.amazon.com/lambda/pricing/
- [A2] https://docs.aws.amazon.com/lambda/latest/dg/gettingstarted-limits.html
- [A3] https://docs.aws.amazon.com/lambda/latest/dg/lambda-runtime-environment.html
- [A4] https://docs.aws.amazon.com/awsaccountbilling/latest/aboutv2/free-tier.html
- [A5] https://docs.aws.amazon.com/awsaccountbilling/latest/aboutv2/free-tier-plans.html
- [A6] https://aws.amazon.com/free/free-tier-faqs/
- [A7] https://docs.aws.amazon.com/lambda/latest/dg/configuration-concurrency.html
- [A8] https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/flat-rate-pricing-plan.html
- [A9] https://github.com/hashicorp/terraform-provider-aws/blob/main/website/docs/r/pricingplanmanager_subscription.html.markdown
- [A10] https://aws.amazon.com/systems-manager/pricing/
- [A11] https://aws.amazon.com/api-gateway/pricing/
- [A12] https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/private-content-restricting-access-to-lambda.html
- [A13] https://docs.aws.amazon.com/cost-management/latest/userguide/budgets-managing-costs.html
- [A14] https://docs.aws.amazon.com/cost-management/latest/userguide/budgets-controls.html
- [A15] https://aws.amazon.com/cloudwatch/pricing/
- [L1] https://aws.amazon.com/cognito/pricing/
- [L2] https://docs.aws.amazon.com/cognito/latest/developerguide/quotas.html
- [P1] https://pricing.us-east-1.amazonaws.com/offers/v1.0/aws/AmazonS3/current/eu-north-1/index.csv
- [P2] https://pricing.us-east-1.amazonaws.com/offers/v1.0/aws/AmazonS3/current/eu-central-1/index.csv
- [P3] https://aws.amazon.com/rds/aurora/dsql/pricing/ (footnote on the account-wide 100 GB)
- [P4] https://pricing.us-east-1.amazonaws.com/offers/v1.0/aws/AWSLambda/current/eu-central-1/index.csv
- [Q1] https://aws.amazon.com/rds/aurora/dsql/pricing/
- [Q2] https://pricing.us-east-1.amazonaws.com/offers/v1.0/aws/AuroraDSQL/current/eu-central-1/index.csv
- [Q3] https://aws.amazon.com/dynamodb/pricing/
- [Q4] https://docs.aws.amazon.com/aurora-dsql/latest/userguide/working-with-postgresql-compatibility-migration-guide.html

Databricks

- [D1] https://docs.databricks.com/aws/en/getting-started/free-edition-limitations
- [D2] https://docs.databricks.com/aws/en/dev-tools/databricks-apps/permissions
- [D3] https://docs.databricks.com/aws/en/oltp/projects/authentication
- [D4] https://docs.databricks.com/aws/en/oltp/projects/external-apps-connect
- [D5] https://docs.databricks.com/aws/en/admin/users-groups/manage-service-principals
- [D6] https://docs.databricks.com/aws/en/dev-tools/auth/oauth-m2m
- [D7] https://docs.databricks.com/aws/en/dev-tools/sql-execution-tutorial
- [D8] https://docs.databricks.com/api/files/v2/file
- [D9] https://docs.databricks.com/aws/en/dev-tools/auth/pat
- [D10] https://docs.databricks.com/aws/en/compute/sql-warehouse/warehouse-types
- [D11] https://docs.databricks.com/aws/en/compute/sql-warehouse/create

Others

- [N1] https://neon.com/docs/introduction/plans
- [N2] https://neon.com/docs/introduction/scale-to-zero
- [N3] https://neon.com/pricing
- [N4] https://neon.com/docs/reference/terraform
- [N5] https://neon.com/docs/auth/overview
- [N6] https://neon.com/docs/introduction/regions
- [N7] https://neon.com/docs/guides/row-level-security
- [V1] https://vercel.com/docs/plans/hobby
- [V2] https://vercel.com/docs/functions/limitations
- [V3] https://vercel.com/docs/fluid-compute
- [V4] https://vercel.com/legal/terms
- [V5] https://vercel.com/pricing
- [V6] https://vercel.com/docs/functions/runtimes/python
- [G1] https://docs.cloud.google.com/free/docs/free-cloud-features
- [G2] https://cloud.google.com/run/pricing
- [G3] https://docs.cloud.google.com/run/docs/about-instance-autoscaling
- [G4] https://docs.cloud.google.com/billing/docs/how-to/budgets-spend-caps
- [C1] https://developers.cloudflare.com/workers/platform/limits/
- [C2] https://developers.cloudflare.com/workers/languages/python/
- [C3] https://developers.cloudflare.com/workers/languages/python/how-python-workers-work/
- [C4] https://developers.cloudflare.com/workers/platform/spend-management/
- [C5] https://developers.cloudflare.com/d1/platform/pricing/
- [R1] https://render.com/docs/free
- [R2] https://render.com/docs/terraform-provider
- [W1] https://docs.railway.com/pricing/free-plan
- [F1] https://docs.fly.io/about/free-plan
- [K1] https://www.koyeb.com/docs/reference/instances
- [K2] https://www.koyeb.com/docs/faqs/pricing
- [S1] https://supabase.com/pricing
- [S2] https://supabase.com/docs/guides/platform/free-project-pausing
- [S3] https://supabase.com/docs/guides/iac/terraform
- [Z1] https://learn.microsoft.com/en-us/azure/azure-sql/database/free-tier?view=azuresql
- [T] Provider owner tier and release dates: https://registry.terraform.io/browse/providers (read through its API, for example https://registry.terraform.io/v1/providers/vercel/vercel)
