# A checkup on many findings

This file holds how many findings are read, judged, read again and laid out, and a checkup opens it before step 2 where the standing findings are more than about a hundred.

## Step 2, the reading and the verdicts

The findings are read a page at a time, by evidence file in place of the groups' order, with `flow find --type finding --by-evidence --summaries --budget 12000`, the next page by the `--from N` its last line prints.
A title settles most, and the evidence is opened where the verdict turns on it.
Each finding read gets a line of a verdicts file, JSON, `{"id", "verdict", "reason"}`, with `"title"` and `"summary"` where it is restated.
The file is the project's, outside the records, so that a session after a compaction, or another session, goes on from it.
Where the run is a task's work, a note of that task names the file, the one write into the records before the report; where it is no task's, the report and the log entry name it.
After the verdicts, a fresh subagent given the titles and summaries alone marks each finding it cannot read without the project and lists the project's own words it met.
Over several hundred findings a second one reads what the first passed, since one reader misses some.

## Step 6, the second reader before the treatment

The restated texts go to fresh readers before anything is written, about thirty findings a reader, grouped by evidence file, under the rules of the `freeze` skill's step 4.
A text read and supported is applied in step 7 with its read, the `set` rows and the `crosscheck` row of a finding in one `flow batch` file in that order, so that the freeze has nothing left to read.
A text flagged is corrected and read again, as the `freeze` skill's step 4 says of a second flag.

## Step 6, the files

The treatment is a `flow batch` file a part the person may take or leave, in place of the two files: the removals, each with the rows it needs, its note, the evidence moved and the question it answered reopened; the restatements; the other questions; the cards.
A row of such a file is as `references/batch.md` of the `flow` skill gives it, which is not the row of `flow set --from`.
Each part is run on the throwaway copy alone, with `flow check` after it, then all of them in that order, and step 7 applies the parts the person took in the same order.
A restatement applied with its read keeps its crosscheck, and the freeze's reader takes only the others.

## What a large run costs

Measured on runs over several hundred findings: a reader of 26 to 33 findings wrote 235,000 to 274,000 tokens to the cache.
A drafter of 49 to 76 findings took 3 to 4 minutes, and a reader 3 to 7.
