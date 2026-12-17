# Psifos API Testing Client

A command-line client for configuring and managing elections against a Psifos instance. The main entry point is [`api-client.py`](api-client.py).

The client authenticates as an administrator, creates elections and questions, uploads voter lists, creates trustees, and controls the election lifecycle through the Psifos operative API.

## Requirements

- Python 3
- Access to a running Psifos instance
- Administrator credentials

Install the Python dependencies:

```bash
$ python -m venv venv
$ source venv/bin/activate
$ pip install -r requirements.txt
```

## Configuration

The script loads `.env` from the current project directory.

```dotenv
ADMIN_USER=
ADMIN_PASSWORD=
ADMIN_URL=
OPERATIVE_URL=
```

| Variable | Description |
| --- | --- |
| `ADMIN_USER` | Psifos administrator username |
| `ADMIN_PASSWORD` | Psifos administrator password |
| `ADMIN_URL` | Public Psifos administration URL |
| `OPERATIVE_URL` | Psifos operative API base URL |

Keep environment files private. `.env` and other `*.env` files are ignored by Git.

## Elections input file

Pass a JSON file containing an `elections` array:

```json
{
  "elections": [
    {
      "short_name": "",
      "long_name": "",
      "description": "",
      "type": "Election",
      "max_weight": 1,
      "randomized_options": false,
      "voters_login_type": "Close",
      "normalized": false,
      "grouped_voters": false,
      "questions": [],
      "trustees": [],
      "voters_file": "padrones/padron_example.csv"
    }
  ]
}
```

The file `elections_template.json` contains the structure of the elections file. It includes:

- Election metadata in the format required by `/create-election`
- Closed questions in `questions`
- Key trustees in `trustees`
- A CSV voter file in `voters_file`; an empty string skips the voter upload

The example voter files use a comma-separated `username,name,weight` format:

```csv
username_1,name_1,weight_1
username_2,name_2,weight_2
username_3,name_3,weight_3
username_4,name_4,weight_4
...
```

## Usage

Run the client with the election file and one operation:

```bash
$ python api-client.py <elections_file> <operation>
```

For example:

```bash
$ python api-client.py elections_file.json config
$ python api-client.py elections_file.json start
$ python api-client.py elections_file.json end
$ python api-client.py elections_file.json tally
$ python api-client.py elections_file.json release
$ python api-client.py elections_file.json delete
```

### Operations

| Operation | Action |
| --- | --- |
| `config` | Create elections, add questions and trustees, upload voter files, and prepare key generation |
| `start` | Start elections |
| `end` | End elections |
| `tally` | Compute election tallies |
| `release` | Release election results |
| `delete` | Delete elections |

The `config` operation uses the election definitions from the JSON file. The remaining operations identify elections by `short_name`.

After releasing results, the client prints the public election URL:

```text
<ADMIN_URL>/booth/<short_name>/public-info
```

## Typical election lifecycle

1. Configure the environment and election JSON file.
2. Run `config` to create the elections and upload their voters.
3. Perform trustee key setup outside this script.
4. Run `start` to open the elections.
5. Collect votes.
6. Run `end` to close the elections.
7. Run `tally` to compute the results.
8. Complete any required partial decryptions.
9. Run `release` to publish the results.
10. Run `delete` only when the test elections should be removed.

## Project files

- [`api-client.py`](api-client.py): main API automation client
- [`elections_template.json`](elections_template.json): example election configuration
- [`padrones/`](padrones/): voter CSV files
- [`requirements.txt`](requirements.txt): Python dependencies
- [`.env.example`](.env.example): environment configuration example

## Notes

- The client disables TLS certificate verification for API and voter-upload requests.
- Use it only against environments you trust, or update the `verify=False` calls to use a valid certificate and leave verification enabled.
- The script waits two seconds between elections for some lifecycle operations.
