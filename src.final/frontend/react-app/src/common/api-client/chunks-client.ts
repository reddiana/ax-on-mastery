import { generateClient } from "aws-amplify/api";
import { GraphQLQuery, GraphQLResult } from "@aws-amplify/api";
import { listChunkingStrategies } from "../../graphql/queries";
import { ListChunkingStrategiesQuery } from "../../API";

const client = generateClient();

export class ChunksClient {
  async listChunkingStrategies(): Promise<
    GraphQLResult<GraphQLQuery<ListChunkingStrategiesQuery>>
  > {
    const result = await client.graphql<GraphQLQuery<ListChunkingStrategiesQuery>>({
      query: listChunkingStrategies,
    });
    return result;
  }
}
