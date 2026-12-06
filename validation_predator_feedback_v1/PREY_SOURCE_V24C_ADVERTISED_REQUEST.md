# v24 advertised file request

The public page's own client bundle (SHA25612671d3bfb1e74199783a65d7e6dded33add2cbddfbf27f03d05505addd0a3a9) explicitly makes an anonymous GET to:
https://data.mendeley.com/public-api/datasets/bszk9ztryp/files?folder_id=root&version=1&$start=0&$limit=1000
with Accept application/vnd.mendeley-public-dataset.1+json. The response is an array of file records. It enables individual downloads only for status COMPLETED, using content_details.download_url with the current page hostname (data.mendeley.com), preserving the published path/query. This is distinct from the earlier guessed /versions/1 URL. No authorization token is supplied.

Acquire the six already-advertised files only, at most3MiB each/12MiB combined, verifying published size and SHA256. Any denial stops the acquisition. Do not execute downloaded scripts, infer asset IDs, or use pending archive requests. This completes the source admission; it does not change any ecological hypothesis or run effect models.
