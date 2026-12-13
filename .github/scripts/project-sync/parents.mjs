import { log, moveIssue } from './sync.mjs';

const PARENT_QUERY = `query($owner:String!,$repo:String!,$issue:Int!){repository(owner:$owner,name:$repo){issue(number:$issue){
  parent{number subIssues(first:100){nodes{state}}}}}}`;

export function hasSubIssues(issue) {
  return (issue.sub_issues_summary?.total ?? 0) > 0;
}

async function parentOf(ctx, number) {
  const { owner, repo } = ctx;
  const data = await ctx.repoClient.graphql(PARENT_QUERY, { owner, repo, issue: number });
  return data.repository.issue.parent;
}

export async function completeParent(ctx, number) {
  const parent = await parentOf(ctx, number);
  if (!parent) return;
  const { nodes } = parent.subIssues;
  const total = nodes.length;
  const completed = nodes.filter((node) => node.state === 'CLOSED').length;
  log(`parent #${parent.number}: ${completed} of ${total} sub-issues closed`);
  if (completed < total) return;
  await moveIssue(ctx, parent.number, 'Done');
}

export async function startParent(ctx, number) {
  const parent = await parentOf(ctx, number);
  if (!parent) return;
  log(`parent #${parent.number}: sub-issue #${number} started`);
  await moveIssue(ctx, parent.number, 'In progress');
}
