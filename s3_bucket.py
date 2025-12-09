####
from langgraph.graph import StateGraph
import boto3
import botocore


# ------------------------------
# 1️⃣ Define Workflow State
# ------------------------------
class State(dict):
    bucket_name: str
    region: str
    tags: dict
    bucket_exists: bool
    status: str


# ------------------------------
# 2️⃣ Node: Validate Input
# ------------------------------
def validate(state: State):
    bucket = state.get("bucket_name")
    region = state.get("region")

    if not bucket:
        raise ValueError("bucket_name is required")

    if not region:
        raise ValueError("region is required")

    print(f"✔ Validated input. Bucket: {bucket}, Region: {region}")
    return state


# ------------------------------
# 3️⃣ Node: Check if Bucket Exists
# ------------------------------
def check_bucket(state: State):
    s3 = boto3.client("s3")
    bucket = state["bucket_name"]

    try:
        s3.head_bucket(Bucket=bucket)
        state["bucket_exists"] = True
        print(f"✔ Bucket already exists: {bucket}")
    except botocore.exceptions.ClientError:
        state["bucket_exists"] = False
        print(f"ℹ Bucket does not exist, needs creation: {bucket}")

    return state


# ------------------------------
# 4️⃣ Node: Create Bucket (only if needed)
# ------------------------------
def create_bucket(state: State):
    if state["bucket_exists"]:
        print("⏭ Skipping creation (bucket already exists).")
        return state

    s3 = boto3.client("s3")
    bucket = state["bucket_name"]
    region = state["region"]

    create_params = {"Bucket": bucket}

    # us-east-1 does not require LocationConstraint
    if region != "us-east-1":
        create_params["CreateBucketConfiguration"] = {
            "LocationConstraint": region
        }

    s3.create_bucket(**create_params)

    print(f"✔ Bucket created: {bucket}")
    return state


# ------------------------------
# 5️⃣ Node: Apply Tags
# ------------------------------
def apply_tags(state: State):
    bucket = state["bucket_name"]
    tags = state.get("tags", {})

    if not tags:
        print("ℹ No tags provided. Skipping tagging.")
        return state

    s3 = boto3.client("s3")

    tag_set = [{"Key": k, "Value": v} for k, v in tags.items()]

    s3.put_bucket_tagging(
        Bucket=bucket,
        Tagging={"TagSet": tag_set}
    )

    print(f"✔ Tags applied: {tags}")
    return state


# ------------------------------
# 6️⃣ Node: Verify Bucket
# ------------------------------
def verify(state: State):
    s3 = boto3.client("s3")
    bucket = state["bucket_name"]

    try:
        s3.head_bucket(Bucket=bucket)
        state["status"] = f"Bucket '{bucket}' is ready"
        print(f"✔ Verification passed: {bucket}")
    except:
        state["status"] = f"Bucket '{bucket}' verification failed"
        print(f"❌ Verification failed: {bucket}")

    return state


# ------------------------------
# 7️⃣ Build Workflow Graph
# ------------------------------
graph = StateGraph(State)

graph.add_node("validate", validate)
graph.add_node("check", check_bucket)
graph.add_node("create", create_bucket)
graph.add_node("tag", apply_tags)
graph.add_node("verify", verify)

graph.set_entry_point("validate")

graph.add_edge("validate", "check")
graph.add_edge("check", "create")
graph.add_edge("create", "tag")
graph.add_edge("tag", "verify")

graph.set_finish_point("verify")

app = graph.compile()


# ------------------------------
# 8️⃣ Run the workflow
# ------------------------------
result = app.invoke({
    "bucket_name": "test-bucket-091220251842",
    "region": "us-east-1",
    "tags": {"env": "dev", "owner": "dev"}
})

print("\nFinal Output:")
print(result)

