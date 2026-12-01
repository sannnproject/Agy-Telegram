import httpx


GITHUB_API = "https://api.github.com"

API_VERSION = "2022-11-28"


class GitHubAPIError(Exception):
    pass


class GitHubClient:
    def __init__(self, token):
        if not token:
            raise ValueError("GitHub token tidak tersedia.")

        self.token = token

        self.client = httpx.AsyncClient(
            base_url=GITHUB_API,
            timeout=30,
            headers={
                "Authorization": f"Bearer {token}",
                "Accept": "application/vnd.github+json",
                "X-GitHub-Api-Version": API_VERSION,
                "User-Agent": "SANN404-AGENT"
            }
        )

    async def request(
        self,
        method,
        endpoint,
        params=None,
        json_data=None
    ):
        try:
            response = await self.client.request(
                method,
                endpoint,
                params=params,
                json=json_data
            )

        except httpx.TimeoutException:
            raise GitHubAPIError(
                "GitHub API mengalami timeout."
            )

        except httpx.RequestError:
            raise GitHubAPIError(
                "Tidak dapat terhubung ke GitHub."
            )

        if response.status_code >= 400:
            try:
                data = response.json()
                message = data.get(
                    "message",
                    "GitHub API request gagal."
                )
            except ValueError:
                message = "GitHub API request gagal."

            raise GitHubAPIError(
                f"GitHub API ({response.status_code}): {message}"
            )

        if response.status_code == 204:
            return None

        try:
            return response.json()
        except ValueError:
            return None

    async def get_user(self):
        return await self.request(
            "GET",
            "/user"
        )

    async def list_repositories(
        self,
        page=1,
        per_page=30,
        sort="updated",
        direction="desc"
    ):
        return await self.request(
            "GET",
            "/user/repos",
            params={
                "visibility": "all",
                "affiliation": "owner,collaborator,organization_member",
                "sort": sort,
                "direction": direction,
                "per_page": min(per_page, 100),
                "page": page
            }
        )

    async def get_repository(
        self,
        owner,
        repository
    ):
        return await self.request(
            "GET",
            f"/repos/{owner}/{repository}"
        )

    async def search_repositories(
        self,
        query,
        page=1,
        per_page=30
    ):
        result = await self.request(
            "GET",
            "/search/repositories",
            params={
                "q": query,
                "page": page,
                "per_page": min(per_page, 100)
            }
        )

        return result

    async def close(self):
        await self.client.aclose()
