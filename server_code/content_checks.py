"""Short checks for the study plan: someone who already does this at work can take a module off their weekly plan by answering
5 questions (4 right). The first option is the right one here; Plan.py shuffles them and keeps the answers on the server.
Skipping changes the plan only: a certificate still needs every module."""

CHECKS: dict = {
    "ops-reliability": [
        ("A call to the model times out. Before you send it again, what must be true?", "Doing it twice does no harm", ["The model is a newer version", "The prompt is shorter", "The first call was free"]),
        ("Why do retries wait a random extra moment?", "So that many callers don't all return at the same second", ["To save tokens", "To give the model time to think", "Because providers require it"]),
        ("The main model is down and you switch to a second one. What has to have happened already?", "The second was tested on the same questions", ["Both come from the same company", "Its price was lower", "The user agreed to the switch"]),
        ("Which error is pointless to send again unchanged?", "The request is badly formed", ["Too many requests", "The server is overloaded", "The connection dropped"]),
        ("A circuit breaker is open. What does the program do?", "It fails at once for a while instead of calling", ["It retries faster", "It doubles the time limit", "It sends the call twice"]),
    ],
    "core-tools": [
        ("Who actually runs the function when a model “calls a tool”?", "Your program", ["The model", "The provider, always", "The user's browser"]),
        ("The model asks for order 881, which belongs to someone else. Where is that stopped?", "In the tool's code, using the signed-in customer", ["In the system prompt", "In the tool's description", "By a lower temperature"]),
        ("What helps a model most to pick the right tool?", "Clear names and descriptions that say when to use each", ["More tools to choose from", "Shorter names", "A longer conversation"]),
        ("A tool fails. What should the model get back?", "What went wrong and what to try instead", ["Nothing", "The full stack trace", "The word “error”"]),
        ("A tool moves money. What belongs in front of it?", "A limit in code and a person's yes for large sums", ["A polite sentence in the prompt", "A larger model", "A second tool that does the same"]),
    ],
    "core-output": [
        ("What does a JSON schema guarantee about a finished answer?", "Its shape", ["That its values are true", "That it is short", "That it came from your documents"]),
        ("The reply stopped at the token limit. What do you have?", "Possibly half a record, so check before using it", ["A valid record", "A refusal", "A cached answer"]),
        ("A letter doesn't give a birth date. What should the schema allow?", "A clear “not stated”", ["Only a date", "Today's date", "An empty record"]),
        ("Where do you check that a discount is at most 20%?", "In code, after reading the output", ["In the schema's title", "Nowhere, the prompt says it", "In the log"]),
        ("The output fails your check. What is a sound first step?", "Send it back once with the exact error", ["Loosen the check", "Retry until it passes", "Save it anyway"]),
    ],
    "adt-data": [
        ("You remove near-duplicates. Between which sets does it matter most?", "Training and test", ["Two training files", "Prompts and logs", "None"]),
        ("What usually helps a fine-tuned model more?", "Fewer, clean examples of the exact task", ["As many scraped examples as possible", "Longer examples", "Examples from another task"]),
        ("Two people label the same 100 rows and often disagree. What do you fix first?", "The labelling instructions", ["The model", "The slower person", "The learning rate"]),
        ("You get customer chats for training. What comes before anything else?", "The right to use them, and personal details taken out", ["Splitting them into chunks", "Translating them", "Choosing a model"]),
        ("How should you split chats into training and test?", "By customer, so nobody is in both", ["Line by line, at random", "Alphabetically", "Longest first"]),
    ],
    "rag-measure": [
        ("Recall@5 is low. Which part do you look at?", "Search", ["The model's wording", "The page design", "The price"]),
        ("The right passage was found and the answer still contradicts it. What failed?", "Faithfulness", ["Recall", "Chunk size", "Speed"]),
        ("Why measure search and answer separately?", "So you know which one to fix", ["It is cheaper", "Models can't do both", "To get a higher score"]),
        ("A test question has no answer in the documents. What is a right result?", "The system says it doesn't know", ["The closest answer", "An empty page", "Such questions don't belong in a test"]),
        ("Out of 20 questions the right page is in the top 3 for 15. What is recall@3, one right page each?", "75%", ["25%", "15%", "60%"]),
    ],
    "evl-sets": [
        ("Where do the best test cases come from?", "Real use, above all real failures", ["The model's own suggestions only", "The product brochure", "Other companies' tests"]),
        ("Which rows may you use as examples in the prompt?", "Rows that are not in the test", ["The hardest test rows", "Any 10%", "All of them"]),
        ("Your average went up and one small group went down a lot. What do you report?", "Both, with the group's own number", ["The average", "Neither", "Only the best group"]),
        ("18 of 20 right against 17 of 20. What can you say?", "Too few cases to tell them apart", ["The first is 5% better", "The second is worse", "Both are ready"]),
        ("When does a test set need new cases?", "When users or the product change, and after each new kind of failure", ["Never, or scores can't be compared", "Every night, all of them", "When the score is too low"]),
    ],
    "evl-errors": [
        ("What comes first in error analysis?", "Reading real conversations", ["Choosing a metric", "Buying a tool", "Writing a judge prompt"]),
        ("One conversation goes wrong in three places. Which do you tag first?", "The earliest", ["The last", "The rudest", "All equally"]),
        ("You have 60 notes on failures. What next?", "Group them and count each group", ["Fix them in the order found", "Average them", "Ask the model for a score"]),
        ("How do you know you've read enough for now?", "New conversations stop showing new kinds of failure", ["After exactly 10", "When the score is good", "When the week is over"]),
        ("A failure has a plain cause in code. Do you need a judge model for it?", "No, fix it and test it with ordinary code", ["Yes, always", "Only in production", "Yes, two of them"]),
    ],
    "evl-observe": [
        ("What does one trace show?", "Every step of one request, in order", ["The average of a day", "The source code", "Only the final answer"]),
        ("Which of these belongs on every trace?", "Model, prompt version, tokens, time", ["The user's password", "The developer's name", "The marketing campaign"]),
        ("Why sample live conversations for review?", "Users do things your test set doesn't contain", ["To replace tests", "To train on them secretly", "To slow the system down"]),
        ("Which signal says most about quality?", "People redo or rephrase the same question", ["Memory use", "Number of servers", "Length of the prompt"]),
        ("What must happen before conversations go to a log many can read?", "Personal details come out", ["They are translated", "They are printed", "They are scored"]),
    ],
}
NEED = 4
