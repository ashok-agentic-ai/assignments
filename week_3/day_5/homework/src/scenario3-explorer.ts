const BASE_URL = "https://jsonplaceholder.typicode.com";
const REQUEST_TIMEOUT_MS = 5000;

interface User {
  id: number;
  name: string;
  username: string;
  email: string;
}

interface Post {
  userId: number;
  id: number;
  title: string;
  body: string;
}

interface MostPostsResult {
  maxPosts: number;
  users: Array<{ userId: number; name: string; postCount: number }>;
}

interface UserAverageTitleLength {
  userId: number;
  name: string;
  postCount: number;
  averageTitleLength: number;
}

async function fetchJsonWithTimeout<T>(
  url: string,
  timeoutMs: number = REQUEST_TIMEOUT_MS
): Promise<T> {
  const controller = new AbortController();
  const timeoutId = setTimeout(() => controller.abort(), timeoutMs);

  try {
    const response = await fetch(url, { signal: controller.signal });
    if (!response.ok) {
      throw new Error(`HTTP ${response.status} ${response.statusText} for ${url}`);
    }
    return (await response.json()) as T;
  } catch (error: unknown) {
    if (error instanceof Error && error.name === "AbortError") {
      throw new Error(`Request timed out after ${timeoutMs}ms: ${url}`);
    }
    throw error;
  } finally {
    clearTimeout(timeoutId);
  }
}

export async function getUsers(): Promise<User[]> {
  return fetchJsonWithTimeout<User[]>(`${BASE_URL}/users`);
}

export async function getPostsByUser(userId: number): Promise<Post[]> {
  return fetchJsonWithTimeout<Post[]>(`${BASE_URL}/posts?userId=${userId}`);
}

export async function getPostById(postId: number): Promise<Post> {
  return fetchJsonWithTimeout<Post>(`${BASE_URL}/posts/${postId}`);
}

async function fetchPostsForAllUsers(users: User[]): Promise<Post[]> {
  // Fetch each user's posts in parallel using /posts?userId={user_id}
  const postsPerUser = await Promise.all(
    users.map((user) => getPostsByUser(user.id))
  );
  return postsPerUser.flat();
}

/**
 * Method 1: Which user has written the most posts?
 */
export function findUserWithMostPosts(
  users: User[],
  posts: Post[]
): MostPostsResult {
  const countsByUserId = new Map<number, number>();
  for (const post of posts) {
    countsByUserId.set(post.userId, (countsByUserId.get(post.userId) ?? 0) + 1);
  }

  let maxPosts = 0;
  for (const count of countsByUserId.values()) {
    if (count > maxPosts) {
      maxPosts = count;
    }
  }

  const topUsers = users
    .map((user) => ({
      userId: user.id,
      name: user.name,
      postCount: countsByUserId.get(user.id) ?? 0,
    }))
    .filter((entry) => entry.postCount === maxPosts && maxPosts > 0);

  return { maxPosts, users: topUsers };
}

/**
 * Method 2: What is the average post title length per user?
 */
export function calculateAverageTitleLengthPerUser(
  users: User[],
  posts: Post[]
): UserAverageTitleLength[] {
  const statsByUserId = new Map<number, { totalLength: number; count: number }>();

  for (const post of posts) {
    const current = statsByUserId.get(post.userId) ?? { totalLength: 0, count: 0 };
    current.totalLength += post.title.length;
    current.count += 1;
    statsByUserId.set(post.userId, current);
  }

  return users.map((user) => {
    const stats = statsByUserId.get(user.id);
    const averageTitleLength =
      stats && stats.count > 0
        ? Number((stats.totalLength / stats.count).toFixed(2))
        : 0;

    return {
      userId: user.id,
      name: user.name,
      postCount: stats?.count ?? 0,
      averageTitleLength,
    };
  });
}

async function main(): Promise<void> {
  // 1. Retrieve all users first
  const users = await getUsers();

  // 2. Fetch posts for each user in parallel via /posts?userId={user_id}
  const posts = await fetchPostsForAllUsers(users);

  const mostPosts = findUserWithMostPosts(users, posts);
  console.log("=== 1. User(s) With the Most Posts ===");
  console.log(JSON.stringify(mostPosts, null, 2));

  const avgTitleLengths = calculateAverageTitleLengthPerUser(users, posts);
  console.log("\n=== 2. Average Post Title Length Per User ===");
  console.table(avgTitleLengths);
}

main().catch((error: unknown) => {
  if (error instanceof Error) {
    console.error("Explorer error:", error.message);
  } else {
    console.error("Explorer error:", error);
  }
});
