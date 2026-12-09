# roger-that

## The purpose
I was once an athlete (tennis) looking to go play tennis in college. Thankfully for me, I was fortunate enough to spend my last two years in highschool at a boarding school with a great group of coaches and recruiters helping me find the perfect school for me. The truth is, that situation is rare. Most seniors and families do not have this opportunity and are forced to spend their time trying to find the right school at the right time. Its difficult to manage. Its time consuming. And, honestly, its annoying. 

## The user
I built roger with the highschool junior/senior/transfer student in mind. They can look for schools given their constraints. They can compare themselves with the level of player on the team they want to play on. They can give different goals for singles and doubles and focus on one or both. They can set a budget (very common for most) that they need to work with. Essentially they can build a shortlist of schools that best match THEIR preferences without having to individually look up every roster, school cost, location, coaches etc. 

## The technical design
Before I get into this I want to preface how I manually created my data and how this would actually differ in production. I, along with my good friend Mr. Gippity (codex), manually scraped information for a hundred or so schools from tuition cost, roster, player UTRs (universal tennis rating), location, majors offered, etc etc. The reason I did this is because the API that would give me the tennis data wasn't free. The purpose of this for now is to show functionality and not necessarily get it perfectly working for a real user base. 

Okay, now, to the technical design. I decided to go with a generator-critic design, mainly because I wanted to try it out but also because it posed an interesting way of ensuring that roger did not mix up tool calls for similar questions. The question "Can I compete at school X" could be interpreted similarly to "Where can I compete", however, the tool-list I have defined in my README.md would solve these queries completely differently. The critic is then there to ensure that roger's response is relevant to the user's query. 

I also included traces for every event in my application including:
1. requests
2. tool selection/calls
3. validation
4. critic reviews
5. profile/shortlist changes
6. timeouts/errors
7. start/shut down

## Judging agent delivery
There are a few ways to judge the agents delivery. 
1. Create a test set of queries with expected tool call order/functionality and see how often the agent calls the right tools
2. I would evaluate if the user's profile constraints get correctly applied
3. I would have human-review of roger's responses alongside the critic to ensure that responses contain useful insights
4. I could judge the critic to see how often it correctly discerns an irrelevant response also by creating a test set with known reuslts

## Cost analysis
