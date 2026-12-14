# Background: X threads

## Notes
X counts characters by weight using the open-source twitter-text configuration (v3): a maximum weighted length of 280, a default weight of 2 for characters outside the listed Latin ranges, emoji parsing enabled (each emoji counts as 2), and every URL transformed to 23 characters.

## Result format
Numbered posts with character counts, alt text for media, optional reply with sources.

## Failure cases
- Account has long-post access and the owner wants one long post: write one post, but keep the first 280 characters strong, since the timeline truncates long posts.
- Breaking news: verify facts before posting; label unconfirmed information.

## Sources (checked 2026-12-13)
- twitter-text configuration v3 (maxWeightedTweetLength 280, scale 100, defaultWeight 200, transformedURLLength 23, emojiParsingEnabled): https://github.com/twitter/twitter-text/blob/master/config/v3.json
- X developer documentation, section on counting characters; the table follows the configuration above.
