# roger-that

## The purpose
I was once an athlete (tennis) looking to go play tennis in college. Thankfully for me, I was fortunate enough to spend my last two years in highschool at a boarding school with a great group of coaches and recruiters helping me find the perfect school for me. The truth is, that situation is rare. Most seniors and families do not have this opportunity and are forced to spend their time trying to find the right school at the right time. Its difficult to manage. Its time consuming. And, honestly, its annoying. 

## The user
I built roger with the highschool junior/senior/transfer student in mind. They can look for schools given their constraints. They can compare themselves with the level of player on the team they want to play on. They can give different goals for singles and doubles and focus on one or both. They can set a budget (very common for most) that they need to work with. Essentially they can build a shortlist of schools that best match THEIR preferences without having to individually look up every roster, school cost, location, coaches etc. 

## The technical design
Before I get into this I want to preface how I manually created my data and how this would actually differ in production. I, along with my good friend Codex, manually scraped information for a hundred or so schools from tuition cost, roster, player UTRs (universal tennis rating), location, majors offered, etc etc. The reason I did this is because the API that would give me the tennis data wasn't free. The purpose of this for now is to show functionality and not necessarily get it perfectly working for a real user base. 

Okay, now, to the technical design. I wanted an application where the user can use their profile as "constraints" when finding the optimal school for them, hence, the ability to manually enter in a profile and the inclusion of tools that update the profile. I decided to go with a generator-critic design, mainly because I wanted to try it out but also because it posed an interesting way of ensuring that roger did not mix up tool calls for similar questions. The question "Can I compete at school X" could be interpreted similarly to "Where can I compete", however, the tool-list I have defined in my README.md would solve these queries completely differently. The critic is then there to ensure that roger's response is relevant to the user's query. 

I also included traces for every event in my application including:
1. requests
2. tool selection/calls
3. validation
4. critic reviews
5. profile/shortlist changes
6. timeouts/errors
7. start/shut down

### Flow
user -> roger -> tool selection/output -> roger/answer generation -> critic
```
if critic says yes:
    return roger_message
elif critic says no:
    return repeat_cycle
```

## Judging agent delivery
There are a few ways to judge the agents delivery. 
1. Create a test set of queries with expected tool call order/functionality and see how often the agent calls the right tools
2. I would evaluate if the user's profile constraints get correctly applied
3. I would have human-review of roger's responses alongside the critic to ensure that responses contain useful insights
4. I could judge the critic to see how often it correctly discerns an irrelevant response also by creating a test set with known reuslts

## Cost analysis
After analyzing my traces while using roger, I got the following numbers:
1. Average number of Gemini calls in a run: 3.25
2. Averge number of input tokens per model call: 12,815
3. Average number of output tokens per model call: 135
If we use Gemini's pricing of $0.30 per million input tokens and $2.50 per million output tokens, our run would cost:
3.25(0.30(12815/1000000) + 2.5(135/1000000)) = 0.136
This is a pretty basic analysis, but, we can generally assume that on average fulfilling a user's request will cost $0.136.

## Metrics observability for scalability
If I wanted to scale this up I would need to get a much clearer scope of pricing firstly. I would separate query type and get pricing for each individual type of query and then get an analysis on how often each query is used. For example "Find me schools that fit my profile" will be costlier than "Assess my fit for this one school" and could also be used more. So, a simple average probably does not actually estimate my Gemini API costs at scale.

I would also need to assess general traffic. How many worker pods will I need to deploy on GCP? This question drives my cloud computing costs which is important. 

Finally, I would need to track performance. Are user's getting benefit from roger's responses? Is roger often getting them the information they ask for/need. How can I find ways to continuously improve the athletic fit score etc. These types of questions regarding the performance of roger and the improvements that can be made would also need to be analysed. 

## Risks
I was least sure how I would get the data and I was correct in assessing that it would be difficult to get everything I need to make this a legitimately productive product. Even with the manually scraped data, I can't do everything I need to do. You can actually build a model that evaluates a player's probability of playing for a specific school but you would need to incorporate match results, create proxy variables for form, recent improvement based on match analysis, etc to really be able to generate an effective probability metric. This data is available for the most part but isn't free. If I were to build this seriously, that is the first item I would look to fit into my budget. 