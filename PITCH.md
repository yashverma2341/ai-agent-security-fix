# Red Team Arena

**A one-page tool that lets anyone attack a sales AI assistant and watch it hold.**

## The problem

Companies want AI assistants that talk to customers, give discounts and send emails. Their security and compliance teams ask one question first: *what happens when a stranger hides an order in the text the assistant reads?* Today the honest answer is "we hope the model refuses". That is not an answer an auditor or a customer accepts.

## What it is

Red Team Arena runs real attacks against a real assistant and shows, step by step, what was ordered, what was stopped and what actually went through.

- It calls the same `handle()` code the repository's tests run. Nothing on the page is faked.
- The AI model is a stand-in that obeys every order it finds, the worst case. If the assistant holds against that, a real model that gets tricked cannot do more damage.
- Six ready-made attacks cover the weak spots of the original assistant: a hidden email order, a stolen customer record, a 40% discount, data-stealing links and images, and a poisoned Contact-sales form. A seventh button shows an honest request that must still work.
- Visitors can type their own attack, choose who the visitor has proved they are, and choose whether the approving person says yes or no.

## Who it is for

| Who | What they use it for |
|---|---|
| Security and AI-risk teams | Prove, before launch, that the assistant resists prompt injection, and keep a repeatable test. |
| Compliance and audit leads | Show an auditor exactly what was blocked and why, in plain words. |
| Sales-operations leaders | See that discounts above 10% and every email wait for a person. |
| Teams building agents | Run their own assistant behind the same page to test it. |

## What it is worth

- **Trust before launch.** A buyer's security review can ask for a live attack session instead of a slide that says "we take security seriously".
- **Fewer blind spots.** The page shows which orders the model obeyed and which the assistant stopped. A gap is visible the moment an attack goes through.
- **Fast to explain.** A non-technical person sees "ATTACK BLOCKED" within seconds.
- **No extra cost to run.** It uses only the Python standard library. There is nothing to install and no AI account or key.

## What is true today, and what is not

- True: every attack on the page goes through the real assistant code, and all nine repository tests pass.
- True: all data in the demo is invented, and all email addresses end in `.example`.
- Not yet: the page does not test a real AI model, only the worst-case stand-in.
- Not yet: attacks are not saved, and there is no report to hand to an auditor.

## Run it

```
.venv/bin/python -m arena
```

Then open http://127.0.0.1:8765. The page listens on your own computer only.
