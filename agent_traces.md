# Deliverable 7: Agent traces

## Question: My embedded web app inside Discord gets blocked by the browser's Content Security Policy whenever it tries to fetch data from my external backend API. Why is this happening and how do I fix it?

Thread: `q1`

**Tools called:**
- `search_discord_docs` with arguments `{'query': 'Embedded App SDK Content Security Policy external API fetches'}`

**Final answer:**

The Content Security Policy (CSP) in Discord's embedded web app sandbox blocks external API requests because Activities are sandboxed to protect users' privacy and security. This sandboxing prevents direct access to external URLs, including your backend API.

To fix this, you must configure URL mappings in the Discord Developer Portal. Specifically:

1. Go to the Discord Developer Portal and navigate to your app's **URL Mappings** section.
2. Add a mapping that redirects your app's external API requests to your backend domain. For example:
   - Map `/api` to `your-backend-api.com`.
3. Use the Embedded App SDK's `patchUrlMappings` API to apply these mappings in your app code.

Example implementation:
```javascript
import { patchUrlMappings } from '@discord/embedded-app-sdk';

async function setupApp() {
  const isProd = process.env.NODE_ENV === 'production';
  if (isProd) {
    patchUrlMappings([{ prefix: '/api', target: 'your-backend-api.com' }]);
  }
  // Proceed with app initialization
}
```

This ensures that external API requests are properly routed through the allowed mappings, bypassing the CSP block.

> Note: This solution works only if your backend API is publicly accessible and the mapping is correctly configured in the Developer Portal.

For more details, refer to the [Networking > Using External Resources](https://discord.com/developers/docs/activities/development-guides/networking#using-external-resources) guide in the Discord Developer Docs.

---

## Question: What is the Gateway Close Event code for Invalid Shard, and can you reconnect?

Thread: `q2`

**Tools called:**
- `search_discord_docs` with arguments `{'query': 'Gateway Close Event code Invalid Shard reconnection'}`

**Final answer:**

The Gateway Close Event code for "Invalid Shard" is not explicitly mentioned in the provided documentation. Additionally, the content does not cover details about reconnection logic or handling for this specific event code.

This is not covered in the Activities/Tutorials docs I can search.

---

## Question: What's today's date?

Thread: `q3`

**Tools called:**
- `get_time` with arguments `{'timezone': 'UTC'}`

**Final answer:**

Today's date is Thursday, 10 December 2026.

---

## Question: What are Linked Roles in Discord?

Thread: `q7`

**Tools called:**
- `search_discord_docs` with arguments `{'query': 'Linked Roles in Discord'}`

**Final answer:**

Linked Roles in Discord are a feature that allows users to earn or gain specific roles in a server by connecting their accounts to third-party services and meeting predefined criteria. These criteria can include having a verified account, achieving certain stats, or having a specific number of followers.

To implement Linked Roles:

1. **App Setup**: Apps must define their own role connection metadata and set up an OAuth2 flow to allow users to authenticate and grant the required `role_connections.write` scope.
2. **Configuration**: Server admins can create a linked role in the server settings under "Roles" and then add requirements by selecting an app from the list of available apps.
3. **User Connection**: Users can connect their accounts to the third-party service by navigating to the "Linked Roles" section in Discord, selecting the role, and authorizing the connection through the OAuth2 consent screen.
4. **Role Assignment**: Once the user connects and meets the criteria, they are granted the linked role.

This feature enables deeper integration between Discord and external services, allowing for more dynamic and personalized role assignments in servers. For more details, refer to the official tutorial on [Configuring App Metadata for Linked Roles](https://github.com/discord/linked-roles-sample).

---

## Question: Give me the .env variables needed for that tutorial, with a comment header containing today's date.

Thread: `q7`

**Tools called:**
- `search_discord_docs` with arguments `{'query': '.env variables for linked roles tutorial'}`
- `get_time` with arguments `{'timezone': 'UTC'}`

**Final answer:**

```
# .env variables for Linked Roles Tutorial
# Date: Thursday, 10 December 2026

DISCORD_CLIENT_ID: <your OAuth2 client ID>
DISCORD_CLIENT_SECRET: <your OAuth2 client secret>
DISCORD_TOKEN: <your bot token>
DISCORD_REDIRECT_URI: https://<your-project-name>.glitch.me/discord-oauth-callback
COOKIE_SECRET: <randomly generated UUID>
```

---

## Question: Hi, what can you help me with?

Thread: `q5`

**Tools called:**
- none

**Final answer:**

I can help you with questions about Discord, such as building Discord apps, Activities, the Embedded App SDK, API, Gateway, or tutorials like Linked Roles and user-installable apps. I can also check Discord's current status or provide information about today's date and time. Just let me know what you need!

---

## Question: Is Discord down right now? Are there any ongoing incidents?

Thread: `b3`

**Tools called:**
- `check_discord_status` with arguments `{}`

**Final answer:**

Discord is currently up and running smoothly with no ongoing incidents. All major services—including API, Gateway, Voice, and Push Notifications—are operational. There are no known issues affecting Discord's services.

---

