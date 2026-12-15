// Single triangle GAS, one raygen and traversal-only hit objects.
#define O(x)                                                                   \
  do {                                                                         \
    auto err_ = (x);                                                           \
    if (err_) {                                                                \
      fprintf(stderr, "%d %s %s\n", __LINE__, optixGetErrorName(err_),         \
              logbuf);                                                         \
      exit(3);                                                                 \
    }                                                                          \
  } while (0)
char logbuf[8192] = {};
size_t sz = sizeof(logbuf);
O(optixInit());
OptixDeviceContext ctx;
OptixDeviceContextOptions co{};
co.logCallbackFunction = [](unsigned, const char *t, const char *m, void *) {
  fprintf(stderr, "%s %s\n", t, m);
};
co.logCallbackLevel = 2;
if(getenv("WW_VALIDATE")) co.validationMode=OPTIX_DEVICE_CONTEXT_VALIDATION_MODE_ALL;
O(optixDeviceContextCreate(nullptr, &co, &ctx));
O(optixDeviceContextSetCacheEnabled(ctx, 0));
unsigned rt = 0, ser = 0;
O(optixDeviceContextGetProperty(ctx, OPTIX_DEVICE_PROPERTY_RTCORE_VERSION, &rt,
                                sizeof(rt)));
O(optixDeviceContextGetProperty(
    ctx, OPTIX_DEVICE_PROPERTY_SHADER_EXECUTION_REORDERING, &ser, sizeof(ser)));
fprintf(stderr, "RT %u SER %u\n", rt, ser);
auto alloc = [](size_t size) {
  void *p;
  CHECK(cudaMalloc(&p, size));
  return (CUdeviceptr)p;
};
OptixBuildInput in{};
in.type = OPTIX_BUILD_INPUT_TYPE_TRIANGLES;
auto &tri = in.triangleArray;
unsigned flags = OPTIX_GEOMETRY_FLAG_DISABLE_ANYHIT;
tri.vertexBuffers = &verts;
tri.numVertices = vertices;
tri.vertexFormat = OPTIX_VERTEX_FORMAT_FLOAT3;
tri.flags = &flags;
tri.numSbtRecords = 1;
OptixAccelBuildOptions opts{};
opts.buildFlags =
    OPTIX_BUILD_FLAG_PREFER_FAST_TRACE;
opts.operation = OPTIX_BUILD_OPERATION_BUILD;
OptixAccelBufferSizes sizes;
O(optixAccelComputeMemoryUsage(ctx, &opts, &in, 1, &sizes));
OptixTraversableHandle gas;
ifstream file("ray.optixir");
string code((istreambuf_iterator<char>(file)), {});
OptixModuleCompileOptions mo{};
OptixPipelineCompileOptions po{};
po.traversableGraphFlags =
    OPTIX_TRAVERSABLE_GRAPH_FLAG_ALLOW_SINGLE_GAS;
po.numAttributeValues = 2;
po.numPayloadValues = 1;
po.pipelineLaunchParamsVariableName = "params";
po.usesPrimitiveTypeFlags = unsigned(OPTIX_PRIMITIVE_TYPE_FLAGS_TRIANGLE);
OptixModule mod;
O(optixModuleCreate(ctx, &mo, &po, code.data(), code.size(), logbuf, &sz,
                    &mod));
OptixProgramGroupDesc desc[3] = {};
desc[0].kind = OPTIX_PROGRAM_GROUP_KIND_RAYGEN;
desc[0].raygen.module = mod;
desc[0].raygen.entryFunctionName = "__raygen__main";
desc[1].kind = OPTIX_PROGRAM_GROUP_KIND_MISS;
desc[2].kind = OPTIX_PROGRAM_GROUP_KIND_HITGROUP;
OptixProgramGroup groups[3];
OptixProgramGroupOptions go{};
sz = sizeof(logbuf);
O(optixProgramGroupCreate(ctx, desc, 3, &go, logbuf, &sz, groups));
OptixPipeline pipeline;
OptixPipelineLinkOptions link{};
link.maxTraceDepth = 1;
sz = sizeof(logbuf);
O(optixPipelineCreate(ctx, &po, &link, groups, 3, logbuf, &sz, &pipeline));
O(optixPipelineSetStackSize(pipeline, 0, 0, 4096, 1));
OptixShaderBindingTable sbt{};
vector<unsigned char> records(3 * OPTIX_SBT_RECORD_HEADER_SIZE);
for (int j = 0; j < 3; j++)
  O(optixSbtRecordPackHeader(groups[j], records.data() +
                                            j * OPTIX_SBT_RECORD_HEADER_SIZE));
sbt.raygenRecord = (CUdeviceptr)upload(records);
sbt.missRecordBase = sbt.raygenRecord + OPTIX_SBT_RECORD_HEADER_SIZE;
sbt.hitgroupRecordBase = sbt.missRecordBase + OPTIX_SBT_RECORD_HEADER_SIZE;
sbt.missRecordCount = sbt.hitgroupRecordCount = 1;
sbt.missRecordStrideInBytes = sbt.hitgroupRecordStrideInBytes =
    OPTIX_SBT_RECORD_HEADER_SIZE;
auto dp = alloc(sizeof(Params));
  auto tmp=alloc(sizes.tempSizeInBytes);
  auto storage=alloc(sizes.outputSizeInBytes);
  O(optixAccelBuild(ctx,0,&opts,&in,1,tmp,sizes.tempSizeInBytes,
                    storage,sizes.outputSizeInBytes,&gas,nullptr,0));
