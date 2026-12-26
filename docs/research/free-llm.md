# Which language models can the assistant use for free or nearly free?

Research for [ticket 56](https://github.com/LorexGitHub/StoreAtlas/issues/56). All pages were read on 2026-12-26. Prices are in US dollars, before tax. No model was called: costs and daily capacities are calculated, and tool-calling quality was not tested on our questions.

## Answer

**Use Claude Haiku 5.5 through the Claude API, on prepaid credits with auto-reload off.** Expected cost is **about $1.60 per 1,000 typical questions**. It is not free: the smallest credit purchase is $5, which covers about 3,100 typical questions and expires after a year.

**Runner-up: Gemma 4 26B on the Cloudflare Workers AI free plan.** It costs $0 and stops with an error at the daily limit, at roughly 80 typical questions a day.

**Check first, because it could beat both:** `databricks-gpt-oss-120b` inside Databricks Free Edition. One user reports that a GPT-OSS model works there, but no official page confirms it. The check takes one request once the Databricks login is renewed.

## What a typical question costs

The assistant answers by calling fixed tools in a simple loop. The assumption is two tool rounds, so three model requests. Each request resends everything before it.

| Request | Input tokens | Output tokens |
|---|---|---|
| 1. Instructions, tool definitions and question (2,300) | 2,300 | 300 |
| 2. The above, plus the first tool call and result (about 1,100) | 3,400 | 300 |
| 3. The above, plus the second tool call and result (about 1,100) | 4,500 | 600 |
| **Total, rounded** | **10,000** | **1,200** |

Output includes the model's thinking, which is billed as output. These counts are estimates and should be replaced with measured usage.

Cost per 1,000 questions = 10 million input tokens × input price + 1.2 million output tokens × output price. Cache discounts are left out, so the figures lean high. Tokenizers differ between providers: Claude's current one produces [about 30% more tokens](https://platform.claude.com/docs/en/about-claude/pricing) than older Claude models for the same text. The table uses the same counts for every model.

## Comparison

### Cost per 1,000 typical questions

| Model and provider | Input / output per 1M tokens | Arithmetic | Per 1,000 questions |
|---|---|---|---|
| GPT-OSS 120B, Databricks Free Edition | No charge, within quota | n/a | $0 (access unverified) |
| Gemma 4 26B, Cloudflare free plan | [Free up to 10,000 neurons a day](https://developers.cloudflare.com/workers-ai/platform/pricing/) | about 124 neurons each | $0, about 80 a day |
| GLM 4.7 Flash, Cloudflare free plan | [Same allowance](https://developers.cloudflare.com/workers-ai/platform/pricing/) | about 99 neurons each | $0, about 101 a day |
| GPT-OSS 120B, Cloudflare free plan | [Same allowance](https://developers.cloudflare.com/workers-ai/platform/pricing/) | about 400 neurons each | $0, about 25 a day |
| Free models on OpenRouter | [$0](https://openrouter.ai/docs/guides/routing/model-variants/free) | 3 requests each | $0, about 16 a day |
| GPT-OSS 120B, Groq free plan | $0 | 11,200 tokens each | $0, at most 17 a day |
| Mistral 5 Nano (public preview) | [$0.105 / $0.30](https://docs.mistral.ai/models/mistral-5-nano) | 1.05 + 0.36 | $1.41 |
| Gemini 2.5 Flash-Lite, paid | [$0.10 / $0.40](https://aistudio.google.com/docs/pricing) | 1.00 + 0.48 | $1.48 |
| **Claude Haiku 5.5** | [$0.10 / $0.50](https://platform.claude.com/docs/en/about-claude/pricing) | 1.00 + 0.60 | **$1.60** |
| GPT-6 Luna | [$0.10 / $0.50](https://developers.openai.com/api/docs/models/gpt-6-luna) | 1.00 + 0.60 | $1.60 |
| GPT-OSS 20B, Groq paid | [$0.17 / $0.36](https://console.groq.com/docs/models) | 1.70 + 0.43 | $2.13 |
| GPT-OSS 120B, Groq paid | [$0.33 / $0.71](https://console.groq.com/docs/models) | 3.30 + 0.85 | $4.15 |
| Gemini 3.1 Flash-Lite, paid | [$0.25 / $1.50](https://aistudio.google.com/docs/pricing) | 2.50 + 1.80 | $4.30 |
| Gemini 3.5 Flash-Lite, paid | [$0.30 / $2.50](https://aistudio.google.com/docs/pricing) | 3.00 + 3.00 | $6.00 |
| Claude Sonnet 5.6, for scale | [$2 / $10](https://platform.claude.com/docs/en/about-claude/pricing) | 20.00 + 12.00 | $32.00 |

If a question needs 30,000 input and 4,000 output tokens instead, Haiku 5.5 costs $3.00 + $2.00 = $5.00 per 1,000. The Cloudflare allowance then falls to about 26 questions a day on Gemma 4.

Neuron arithmetic, using Cloudflare's [published rates](https://developers.cloudflare.com/workers-ai/platform/pricing/): Gemma 4 26B is 0.01 × 9,091 + 0.0012 × 27,273 = 124; GLM 4.7 Flash is 0.01 × 5,500 + 0.0012 × 36,400 = 99; GPT-OSS 120B is 0.01 × 31,818 + 0.0012 × 68,182 = 400.

### Tool calling, limits, data use and spending cap

| Provider | Tool calling | Rate limits | Prompts used for training | Hard spending cap |
|---|---|---|---|---|
| Databricks Free Edition | [GPT-OSS 120B is listed](https://docs.databricks.com/aws/en/machine-learning/model-serving/function-calling); parallel calls are not supported | Not published for Free Edition | Not confirmed for these endpoints | Nothing to bill; [exceeding the quota shuts off compute](https://docs.databricks.com/aws/en/getting-started/free-edition-limitations) |
| Cloudflare, free plan | [Gemma 4 26B](https://developers.cloudflare.com/workers-ai/models/gemma-4-26b-a4b-it/), [GLM 4.7 Flash](https://developers.cloudflare.com/workers-ai/models/glm-4.7-flash/) and [GPT-OSS 120B](https://developers.cloudflare.com/workers-ai/models/gpt-oss-120b/): yes | [300 requests a minute](https://developers.cloudflare.com/workers-ai/platform/limits/), 10,000 neurons a day | [No](https://developers.cloudflare.com/workers-ai/platform/data-usage/) | Yes: [requests fail at the daily limit](https://developers.cloudflare.com/workers-ai/platform/pricing/) |
| Claude API | Yes, with [strict mode](https://platform.claude.com/docs/en/agents-and-tools/tool-use/strict-tool-use), which makes tool inputs follow the JSON schema | [Start tier](https://platform.claude.com/docs/en/api/rate-limits): 4,000 requests and 2M input tokens a minute. New accounts may start lower | [No, by default](https://privacy.claude.com/en/articles/7996868-is-my-data-used-for-model-training) | Yes: [calls stop when credits run out](https://support.claude.com/en/articles/8977456-how-do-i-pay-for-my-claude-api-usage), plus a [monthly limit you set](https://platform.claude.com/docs/en/api/rate-limits) |
| OpenAI | [Yes](https://developers.openai.com/api/docs/models/gpt-6-luna), but with reasoning on it needs the Responses API | [5,000 requests a minute](https://developers.openai.com/api/docs/models/gpt-6-luna) on the first paid tier; no free tier for this model | [No, by default](https://developers.openai.com/api/docs/guides/your-data) | Yes: [per organization, project or key](https://developers.openai.com/api/docs/guides/spend-limits); can overshoot slightly |
| Gemini API, paid | [Yes](https://aistudio.google.com/docs/models/gemini-3.1-flash-lite) (checked for 3.1 Flash-Lite) | [Shown in the account](https://aistudio.google.com/docs/rate-limits) for these models | [No](https://aistudio.google.com/docs/terms) | Yes, but [about 10 minutes late](https://aistudio.google.com/docs/billing) |
| Mistral | [Yes](https://docs.mistral.ai/models/mistral-5-nano) | Shown in the account | [Opt-out exists](https://help.mistral.ai/en/articles/455207); the default for prepaid API use is unconfirmed | Yes: [requests fail at the limit](https://docs.mistral.ai/admin/billing-usage/limits) |
| Groq | [Yes](https://console.groq.com/docs/tool-use/overview), no parallel calls on GPT-OSS | [10 requests a minute, 100 a day; 8,000 tokens a minute, 200,000 a day](https://console.groq.com/docs/rate-limits) | Agreement [limits use of inputs](https://console.groq.com/docs/legal/services-agreement) to running the service, legal and policy needs | Paid plans only; [can overshoot slightly](https://console.groq.com/docs/spend-limits) |
| OpenRouter, free models | Depends on the model | [20 a minute, 50 a day](https://openrouter.ai/docs/api/reference/limits); 1,000 a day after buying $10 of credits | [Depends on the provider and account settings](https://openrouter.ai/docs/guides/privacy/provider-logging) | [Credit limit per key](https://openrouter.ai/docs/guides/routing/model-variants/free) |

## Free options that do not work here

- **Gemini free tier.** Google's terms say: "You may use only Paid Services when making API Clients available to users in the European Economic Area, Switzerland, or the United Kingdom" ([terms](https://aistudio.google.com/docs/terms)). A public demo reachable from Germany falls under that rule. Several Flash and Flash-Lite models are [free of charge](https://aistudio.google.com/docs/pricing) otherwise.
- **Mistral free mode.** It includes [no API usage](https://docs.mistral.ai/admin/billing-usage/usage-limits); model requests fail with status 402 until prepaid credits or a paid plan are added.
- **Groq free plan.** A typical question uses about 11,200 tokens, above the limit of 8,000 a minute, so one question can stall. The limits page calls its table the Developer plan base, but the [models page](https://console.groq.com/docs/models) gives that plan 250,000 tokens a minute. This note therefore reads the smaller table as the free plan. That reading is an inference.
- **Claude and OpenAI free tiers.** Claude has [no free tier, trial or starting credits](https://platform.claude.com/docs/en/about-claude/pricing). GPT-6 Luna is [not supported on OpenAI's free tier](https://developers.openai.com/api/docs/models/gpt-6-luna).

## Databricks Free Edition in detail

- The official limits say only ["Certain models not available"](https://docs.databricks.com/aws/en/getting-started/free-edition-limitations), with no list. The [overview](https://docs.databricks.com/aws/en/getting-started/free-edition) does promise experimenting with foundation models and AI Playground.
- Community posts, not confirmed by Databricks, say Claude and GPT endpoints have a [rate limit of 0](https://community.databricks.com/t5/generative-ai/endpoint-error/td-p/166128) on free workspaces, while Llama models are exempt. The people who hit that error said they were on paid workspaces, so the evidence is mixed.
- One user reports [GPT-OSS working in Free Edition](https://community.databricks.com/t5/databricks-free-edition-help/not-able-to-serve-or-interact-with-llms-in-databricks-free/m-p/122536). Earlier posts in the same thread report failures with other models.
- Exceeding the quota shuts off the workspace's compute [for the rest of the day, or in extreme cases the month](https://docs.databricks.com/aws/en/getting-started/free-edition-limitations). Whether model calls count toward that quota is not stated. If they do, a busy assistant could take the dashboard down.
- Outbound internet access is [restricted to a limited set of trusted domains](https://docs.databricks.com/aws/en/getting-started/free-edition-limitations), with no published list. **A backend hosted as a Databricks App may be unable to reach Claude, Cloudflare or any other outside model.**

## Why Claude Haiku 5.5

1. **It has two brakes that need no code.** Without auto-reload, Anthropic says you can [no longer call the API](https://support.claude.com/en/articles/8977456-how-do-i-pay-for-my-claude-api-usage) once credits run out. A monthly limit sits on top. OpenAI warns that its prepaid balance is [not an instant cutoff](https://help.openai.com/en/articles/8264644-how-does-prepaid-billing-work).
2. **Tool inputs follow our schema** in strict mode, which suits a small set of fixed tools. This checks the shape of the input, not whether the model picked the right tool or period.
3. **The public benchmarks favour it over GPT-6 Luna at the same price**, for example [39.2% against 16.4% on Terminal-Bench 4.0](https://www.anthropic.com/claude-haiku-5-5). Anthropic published those numbers itself, and they measure coding and computer use, not sales questions.
4. **It will stay available.** Retirement is [not sooner than 7 October 2027](https://platform.claude.com/docs/en/models/haiku-5-5/overview). Mistral 5 Nano is slightly cheaper but is a [public preview released on 17 December 2026](https://docs.mistral.ai/models/mistral-5-nano).

Anthropic suggests [`low` effort for short tool tasks and `medium`, the default, for most work](https://platform.claude.com/docs/en/build-with-claude/effort). Start at `medium` and compare `low` on our own questions.

## Expected bill

| Questions a month | Haiku 5.5 |
|---|---|
| 100 | $0.16 |
| 500 | $0.80 |
| 3,000 | $4.80 |

The bill in practice is the $5 credit purchase. An abusive visitor can use up the balance, so the demo still needs its own daily limits per login and in total.

## What would break this recommendation

- **The budget must be exactly 0 euros.** Use the Cloudflare runner-up, or Databricks GPT-OSS if the check passes.
- **The backend runs as a Databricks App and outside calls are blocked.** Then only a Databricks-hosted model works, or the backend must run elsewhere.
- **GPT-OSS 120B works on Free Edition and handles our questions reliably.** It would then win on cost and keep data in one place.
- **Haiku fails our own test questions.** The next step up, Claude Sonnet 5.6, costs about 20 times as much at the same token counts.
- **Questions use far more tokens than assumed**, for example by sending raw rows to the model. Tools should return small summaries. Above 100,000 input tokens in one request, Haiku's prices [rise five times](https://platform.claude.com/docs/en/about-claude/pricing).
- **Prices or free limits change.** Keep the model name and provider in configuration.

## Unverified

- Which models Free Edition serves, at what rate, and whether calls use the daily quota.
- Whether a Free Edition app can reach outside model APIs.
- Tool-calling reliability of every model here on Store Atlas questions, in English or German.
- Real token counts per question.
- Whether the Groq limits quoted are the free plan's, and the Gemini and Mistral limits shown only inside an account.
- Mistral's default training setting for prepaid API use.
- Data-use terms for the Databricks-hosted models. The [Databricks AI trust page](https://docs.databricks.com/aws/en/databricks-ai/databricks-ai-trust) covers its assistive features, not these endpoints.
