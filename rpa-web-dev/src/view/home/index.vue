<template>
  <div class="home-view">
    <div class="top-nav">
      <div class="left">
        <img src="@/assets/logo.png" alt="" />
        RPA办公自动化
      </div>
      <img src="@/assets/exit.png" alt="" class="close" @click="finished" />
    </div>
    <div class="content">
      <img src="@/assets/mechine.png" alt="" class="mechine" />
      <div class="page" v-loading="fengmianUploadLoading">
        <el-form
          ref="form"
          :model="object"
          :rules="rules"
          label-width="120px"
          label-position="left"
        >
          <div class="form-content">
            <el-row>
              <el-col :span="10">
                <el-form-item label="方案平台账号" prop="gldUsername">
                  <el-input v-model="object.gldUsername"></el-input>
                </el-form-item>
              </el-col>
              <el-col :span="10" :offset="4">
                <el-form-item label="方案平台密码" prop="gldPassword">
                  <el-input
                    v-model="object.gldPassword"
                    type="password"
                    show-password
                  ></el-input>
                </el-form-item>
              </el-col>
            </el-row>
            <el-row>
              <el-col :span="10">
                <el-form-item label="OA平台账号" prop="OAusername">
                  <el-input v-model="object.OAusername"></el-input>
                </el-form-item>
              </el-col>
              <el-col :span="10" :offset="4">
                <el-form-item label="OA平台密码" prop="OApassword">
                  <el-input
                    v-model="object.OApassword"
                    type="password"
                    show-password
                  ></el-input>
                </el-form-item>
              </el-col>
            </el-row>
            <el-row>
              <el-col :span="10">
                <el-form-item label="经办人" prop="handled">
                  <el-input v-model="object.handled"></el-input>
                </el-form-item>
              </el-col>
              <el-col :span="10" :offset="4">
                <el-form-item label="手机号码" prop="phone">
                  <el-input v-model="object.phone" type="number"></el-input>
                </el-form-item>
              </el-col>
            </el-row>
            <el-row>
              <el-col :span="10">
                <el-form-item label="部门" prop="department">
                  <el-input v-model="object.department"></el-input>
                </el-form-item>
              </el-col>
              <el-col :span="10" :offset="4">
                <el-form-item label="份数" prop="many">
                  <el-input v-model.number="object.many"></el-input>
                </el-form-item>
              </el-col>
            </el-row>
            <el-row>
              <el-col :span="10">
                <el-form-item label="方案类别：" prop="selectType">
                  <el-cascader
                    v-model="selectType"
                    :options="options"
                    @change="handleChange"
                  />
                </el-form-item>
              </el-col>
            </el-row>
            <el-form-item label="授权书路径">
              <div class="authorization-box">
                <el-input
                  v-model="object.authorization_path"
                  placeholder="E:\PythonProject\xxx授权书"
                ></el-input>
                <el-upload
                  ref="authorizationUpload"
                  class="upload-demo"
                  action="http://127.0.0.1:9394/api/uploadAuthorization"
                  :show-file-list="false"
                  :limit="1"
                  accept=".pdf, .doc, .docx"
                  :on-success="
                    (response, file) =>
                      handleSuccess('authorization_path', response, file)
                  "
                  :on-error="handleError"
                  :on-exceed="handleExceedAuth"
                >
                  <el-button type="primary" class="select-btn"
                    >选择文件</el-button
                  >
                </el-upload>
              </div>
            </el-form-item>
            <el-form-item label="封面文件路径">
              <div class="authorization-box">
                <el-input
                  v-model="object.fengmian_path"
                  placeholder="E:\PythonProject\xxx封面文件"
                ></el-input>
                <el-upload
                  ref="fengmianUpload"
                  class="upload-demo"
                  action="http://127.0.0.1:9394/api/uploadFengMian"
                  :show-file-list="false"
                  :limit="1"
                  accept=".pdf, .doc, .docx"
                  :on-success="
                    (response, file) =>
                      handleSuccess('fengmian_path', response, file)
                  "
                  :on-error="handleError"
                  :on-exceed="handleExceedFM"
                  :before-upload="handleBeforeUploadFM"
                >
                  <el-button type="primary" class="select-btn"
                    >选择文件</el-button
                  >
                </el-upload>
              </div>
            </el-form-item>
          </div>
        </el-form>
        <div class="search" style="text-align: right; margin-bottom: 10px">
          <el-input
            v-model="query.inputValue"
            style="width: 240px"
            placeholder="请输入搜索关键词"
            clearable
            @clear="handleSearch"
          >
            <template #append>
              <el-button :icon="Search" @click="handleSearch" />
            </template>
          </el-input>
        </div>
        <div class="table">
          <ELTable
            ref="tableRef"
            selection
            :tableData="tableData"
            v-model:selectTable="selectPersonList"
            v-loading="loading"
            :maxSelectNumber="selectType[0] == '1' ? maxSelectNumber : 1"
            rowKey="ID"
            @getList="handleListChange"
          >
          </ELTable>
        </div>

        <div class="btn-box">
          <el-button
            type="primary"
            @click="getList"
            :loading="btnLoading"
            v-show="showLogin"
            >登录</el-button
          >
          <el-button
            type="primary"
            @click="loadFile"
            :loading="btnLoading"
            v-show="!showLogin"
            >执行</el-button
          >

          <div class="tips-box">
            <span class="tips">tips:</span>
            <span>{{ tips }}</span>
          </div>
        </div>

        <div class="setting" @click="dialogVisible = true">
          <img src="@/assets/setting.png" alt="" />
        </div>
      </div>
    </div>

    <!-- 编辑OA模板 -->
    <el-dialog
      v-model="dialogVisible"
      title="编辑OA模板"
      width="620"
      align-center
    >
      <el-form
        ref="form"
        :model="templateObj"
        :rules="rules"
        label-width="100px"
        label-position="left"
      >
        <div class="form-content">
          <el-row>
            <el-col :span="24">
              <el-form-item label="方案类别：" prop="editType">
                <el-cascader
                  v-model="templateObj.editType"
                  :options="options"
                  @change="handleChange1"
                />
              </el-form-item>
            </el-col>
          </el-row>
          <el-row>
            <el-col :span="24">
              <el-form-item label="办事事由：" prop="purpose">
                <el-input
                  type="textarea"
                  :rows="3"
                  v-model="templateObj.purpose"
                ></el-input>
              </el-form-item>
            </el-col>
          </el-row>
          <el-row>
            <el-col :span="24">
              <el-form-item label="备注：" prop="remark">
                <el-input
                  type="textarea"
                  :rows="3"
                  v-model="templateObj.remark"
                ></el-input>
                <span>注：方案名称和工程名称用 () 替代</span>
              </el-form-item>
            </el-col>
          </el-row>
        </div>
      </el-form>
      <template #footer>
        <div class="dialog-footer">
          <el-button @click="dialogVisible = false">取消</el-button>
          <el-button type="primary" @click="editOATemplate"> 保存 </el-button>
        </div>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import {
  loginSystem,
  getToDoList,
  downloadZip,
  printHandSignature,
  getConfigData,
  loginOAGLD,
  getCompleteList,
  exitProcess,
  saveTemplate
} from '@/api/index'
import { ElMessage } from 'element-plus'
import { Search } from '@element-plus/icons-vue'
import type { FormInstance, FormRules, Action } from 'element-plus'
const object = ref<any>({
  OAusername: '事业部测试001',
  OApassword: 'aa123456',
  gldUsername: '测试',
  gldPassword: 'password',
  authorization_path: '',
  fengmian_path: '',
  attachFile: '',
  // E:\\PythonProject\\封面格式（2025年2月）.pdf,E:\\PythonProject\\流程示意2025.pdf
  handled: '郑志涛',
  phone: '13549805708',
  department: '华北局',
  many: 8
})
const templateObj = ref<any>({
  purpose: '',
  remark: ''
})
const rules = reactive<FormRules>({
  gldUsername: [
    { required: true, message: '请输入方案平台账号', trigger: 'blur' }
  ],
  gldPassword: [
    { required: true, message: '请输入方案平台密码', trigger: 'blur' }
  ],
  OAusername: [
    { required: true, message: '请输入OA平台账号', trigger: 'blur' }
  ],
  OApassword: [
    { required: true, message: '请输入OA平台密码', trigger: 'blur' }
  ],
  // handled: [{ required: true, message: '请输入经办人', trigger: 'blur' }],
  // phone: [{ required: true, message: '请输入号码', trigger: 'blur' }],
  // department: [{ required: true, message: '请输入部门', trigger: 'blur' }],
  selectType: [{ required: true, message: '请输入方案类别', trigger: 'blur' }],
  many: [{ required: true, message: '请输入份数', trigger: 'blur' }]
})

interface Iquery {
  pageSize: number
  pageNo: number
  inputValue: string
  // projectCode?: string;
  // projectName?: string;
}
let query = ref<Iquery>({
  pageSize: 25,
  pageNo: 1,
  inputValue: ''
  // projectCode: "",
  // projectName: "",
})
const tableData = ref({
  list: [],
  headerList: [
    {
      label: '方案名称',
      prop: 'name'
      // align: "center",
    }
  ],
  total: 0
})

const options = [
  {
    value: '1',
    label: '手签章流程',
    children: [
      {
        value: '1-1',
        label: '手签章流程1（需上传流程单）'
        // children: [
        //   {
        //     value: "consistency",
        //     label: "Consistency",
        //   },
        // ],
      },
      {
        value: '1-2',
        label: '手签章流程2（无需上传流程单）'
        // children: [
        //   {
        //     value: "side nav",
        //     label: "Side Navigation",
        //   },
        //   {
        //     value: "top nav",
        //     label: "Top Navigation",
        //   },
        // ],
      }
    ]
  },
  {
    value: '2',
    label: '一般流程'
  },
  {
    value: '3',
    label: '四类流程',
    children: [
      {
        value: '3-1',
        label: '一类'
      },
      {
        value: '3-2',
        label: '二类'
      },
      {
        value: '3-3',
        label: '三类'
      },
      {
        value: '3-4',
        label: '四类'
      }
    ]
  }
]

const showLogin = ref(true)
const loading = ref(false)
const selectType: any = ref(['2'])
const tips: any = ref('--')
const btnLoading = ref(false)
const selectPersonList: any = ref()
const currentRow = ref()
const tableRef = ref()
const authorizationUpload = ref()
const fengmianUpload = ref()
const fengmianUploadLoading = ref(false)
const form = ref<FormInstance>()
const maxSelectNumber = ref(2)
const dialogVisible = ref(false)
const getList = () => {
  // getToDoList().then((res: any) => {
  //   console.log(res);
  //   if (res.code == 200) {
  //     tableData.value.list = res.data;
  //     showLogin.value = false;
  //   }
  // });
  if (!form.value) return
  if (!object.value.fengmian_path && selectType.value[0] == '1') {
    return ElMessage.error('请添加封面文件')
  }
  if (
    !object.value.authorization_path &&
    (selectType.value[0] == '2' || selectType.value[0] == '3')
  ) {
    return ElMessage.error('请添加授权书')
  }
  object.value.selectType = selectType.value
  form.value.validate(async (valid: any) => {
    if (valid) {
      tips.value = '登录中...'
      btnLoading.value = true
      try {
        const loginRes = await loginSystem(object.value)
        if (loginRes.code == 200) {
          if (selectType.value[0] == '2' || selectType.value[0] == '3') {
            // 一般流程和四类
            tips.value = '请求待办列表...'
            getToDoList().then((res: any) => {
              tips.value = '请选择'
              tableData.value.list = res.data.data
              tableData.value.total = res.data.total
              maxSelectNumber.value = res.data.count
              showLogin.value = false
            })
          } else if (selectType.value[1] == '1-1') {
            if (loginRes.data && loginRes.data.data?.length) {
              console.log('loginRes', loginRes)
              // 手签章1若与用户上传的封面文件匹配不到，则需用户自选
              tips.value = '请选择'
              tableData.value.list = loginRes.data.data
              tableData.value.total = loginRes.data.total
              maxSelectNumber.value = loginRes.data.count
              showLogin.value = false
              ElMessage({
                message: '未匹配到与封面文件对应的审批流程单，请自行选择',
                type: 'warning'
              })
            } else {
              // 手签章1与用户上传的封面文件匹配到，提示是否结束流程
              taskFinished(loginRes)
            }
          } else {
            taskFinished(loginRes)
          }
        } else {
          tips.value = loginRes.message
        }
      } catch (error) {
        tips.value = error
      } finally {
        btnLoading.value = false
      }
    } else {
      console.log('error submit!')
    }
  })
}
const finished = () => {
  ElMessageBox.confirm('是否退出程序？', {
    confirmButtonText: '是',
    cancelButtonText: '否',
    type: 'success'
  })
    .then(() => {
      exitTask()
    })
    .catch(() => {
      window.location.reload()
    })
}
// 任务流程结束
const taskFinished = (result: any) => {
  if (result.code == 200) {
    ElMessageBox.alert(result.message, '', {
      confirmButtonText: '确定',
      callback: (action: Action) => {
        window.location.reload()
        object.value.fengmian_path = ''
      }
    })
  } else {
    // window.location.reload()
    ElMessage({
      message: '流程出错啦！',
      type: 'error'
    })
  }
}

const loadFile = () => {
  // console.log(selectPersonList.value[0]);
  // console.log(selectType.value);
  let attachFile = object.value.attachFile ? object.value.attachFile : ''
  let fengmian_path = object.value.fengmian_path
    ? object.value.fengmian_path
    : ''
  let params = {
    select:
      selectType.value[0] == '1'
        ? selectPersonList.value
        : selectPersonList.value[0],
    selectType: selectType.value,
    many: object.value.many,
    attachFile: attachFile,
    namePhoneDepartment: {
      phone: object.value.phone,
      name: object.value.handled,
      department: object.value.department
    },
    fengmian_path: fengmian_path
  }
  if (selectType.value[0] == '2' || selectType.value[0] == '3') {
    downloadZip(params).then((res: any) => {
      console.log(res)
      taskFinished(res)
    })
  } else {
    printHandSignature(params).then((res: any) => {
      // console.log(res)
      taskFinished(res)
    })
  }
}

const handleChange = (value: any) => {
  console.log(value)
}

const selectedFile = ref<File | null>(null)
const category = ref('file_uploads') // 默认分类
const paths = ref<string[]>([]) // 保存获取到的路径列表

const handleFileChange = (event: Event) => {
  const target = event.target as HTMLInputElement
  if (target.files && target.files[0]) {
    selectedFile.value = target.files[0]
    console.log(`选择的文件: ${selectedFile.value.name}`)
  }
}

const getData = async () => {
  try {
    const { code, data } = await getConfigData()
    if (code == 200) {
      object.value = data
      if (data.selectType) {
        selectType.value = JSON.parse(data.selectType.replace(/'/g, '"'))
      }
      // object.value.fengmian_path = ''
    }
  } catch (error) {
    console.error('获取数据失败：', error)
  }
  // try {
  //   const response = await axios.get("/get-path", {
  //     params: { category: category.value },
  //   });
  //   paths.value = response.data.paths || [];
  // } catch (error) {
  //   console.error("获取路径失败:", error);
  // }
}

const handleSuccess = (type: string, response: any, file: any) => {
  if (response && response.path) {
    if (type === 'authorization_path') {
      object.value.authorization_path = response.path.replace('\\\\', '\\')
    } else if (type === 'fengmian_path') {
      object.value.fengmian_path = response.path.replace('\\\\', '\\')
    }
    ElMessage.success('文件选择成功')
  }
  fengmianUploadLoading.value = false
}
// 清空上传文件列表，允许重新上传
const handleExceedAuth = (files, fileList) => {
  authorizationUpload.value.clearFiles()
  authorizationUpload.value.handleStart(files[0])
  authorizationUpload.value.submit()
}
const handleExceedFM = (files, fileList) => {
  fengmianUpload.value.clearFiles()
  fengmianUpload.value.handleStart(files[0])
  fengmianUpload.value.submit()
}
const handleError = (err, file) => {
  console.error('上传失败：', err)
  fengmianUploadLoading.value = false
  ElMessage.error('文件选择失败')
}

const handleBeforeUploadFM = () => {
  fengmianUploadLoading.value = true
  return true
}

// 已办流程--分页
const handleListChange = (val) => {
  query.value.pageNo = val.page
  query.value.pageSize = val.size
  getCompleted()
}

// 搜索
const handleSearch = () => {
  query.value.pageNo = 1
  query.value.pageSize = 25
  getCompleted()
}

const getCompleted = () => {
  loading.value = true
  getCompleteList(query.value).then((res: any) => {
    loading.value = false
    if (res.code === 200) {
      tableData.value.list = res.data.data
      tableData.value.total = res.data.total
    }
  })
}

// 退出程序
const exitTask = async () => {
  const res = await exitProcess()
  if (res.code !== 200) {
    ElMessage.error(res.message)
  }
}

// OA模板弹出框
const handleDialog = () => {
  dialogVisible.value = true
}
const handleChange1 = (val) => {
  if (val[0] == '1' && val[1] == '1-1') {
    templateObj.value.purpose = ''
    templateObj.value.remark = '方案已经审批，现申请手签章，请领导批阅。'
  } else if (val[0] == '1' && val[1] == '1-2') {
    templateObj.value.purpose = ''
    templateObj.value.remark = '技术材料现申请手签章，请领导审批！'
  } else if (val[0] == '2') {
    templateObj.value.purpose =
      'xx现处于施工阶段， xx已经审批，现需申请股份公章盖章事宜。经核查，此方案不属于授权书备注范围内。'
    templateObj.value.remark = ''
  } else if (val[0] == '3' && val[1] == '3-1') {
    templateObj.value.purpose =
      'xx现处于施工阶段， xx已经审批，现需申请股份公章盖章事宜。经核查，此方案属于授权书备注范围内第一类。'
    templateObj.value.remark = ''
  } else if (val[0] == '3' && val[1] == '3-2') {
    templateObj.value.purpose =
      'xx现处于施工阶段， xx已经审批，现需申请股份公章盖章事宜。经核查，此方案属于授权书备注范围内第二类。'
    templateObj.value.remark = ''
  } else if (val[0] == '3' && val[1] == '3-3') {
    templateObj.value.purpose =
      'xx现处于施工阶段， xx已经审批，现需申请股份公章盖章事宜。经核查，此方案属于授权书备注范围内第三类。'
    templateObj.value.remark = ''
  } else if (val[0] == '3' && val[1] == '3-4') {
    templateObj.value.purpose =
      'xx现处于施工阶段， xx已经审批，现需申请股份公章盖章事宜。经核查，此方案属于授权书备注范围内第四类。'
    templateObj.value.remark = ''
  }
}
// 编辑OA模板
const editOATemplate = async () => {
  const res = await saveTemplate(templateObj.value)
  if (res.code == 200) {
    ElMessage({
      message: '保存成功',
      type: 'success'
    })
  } else {
    ElMessage({
      message: '保存失败',
      type: 'error'
    })
  }
}

onMounted(() => {
  getData()
})
</script>

<style lang="scss" scoped>
.home-view {
  display: flex;
  flex-direction: column;
  height: 100%;
  padding-bottom: 15px;
  overflow: hidden;
}
.top-nav {
  display: flex;
  justify-content: space-between;
  align-items: center;
  height: 80px;
  padding: 0 20px;
  box-sizing: border-box;
  .left {
    display: flex;
    align-items: center;
    height: 100%;
    color: #000;
    font-weight: 800;
    font-size: 25px;
    font-style: italic;
    img {
      height: 100%;
      margin-right: 10px;
    }
  }
  img {
    height: 40%;
  }
  .close {
    cursor: pointer;
  }
}

.content {
  position: relative;
  display: flex;
  justify-content: center;
  width: 100%;
  height: calc(100% - 90px);
  .mechine {
    position: absolute;
    top: 34%;
    left: 7%;
    width: 100px;
    height: 100px;
  }
  .page {
    position: relative;
    width: 70%;
    height: 100%;
    padding: 30px 0;
    box-sizing: border-box;
    background-color: rgba(255, 255, 255, 0.7);
    border-radius: 40px;
    overflow: auto;
    .search {
      position: relative;
      width: 80%;
      margin: auto;
    }
    .btn-box {
      margin-top: 20px;
      text-align: center;
      .tips-box {
        margin-top: 20px;
        color: gray;
      }
    }
    .setting {
      position: absolute;
      left: 2%;
      bottom: 2%;
      width: 50px;
      height: 50px;
      img {
        width: 100%;
        height: 100%;
      }
    }
  }
}

.form-content {
  width: 80%;
  margin: auto;
}

.table {
  width: 80%;
  margin: 0 auto;
}
.authorization-box {
  display: flex;
  width: 100%;
  .select-btn {
    margin-left: 10px;
  }
}

::v-deep(.el-table__header-wrapper) {
  thead tr {
    background-color: #0b1218;
  }
}
::v-deep(.el-table__inner-wrapper) {
  .cell-class-name span {
    cursor: pointer;
  }
}
// ===========================================使用::v-deep()
// 使用el-input类型type=“number” 时，取消右边的上下箭头
::v-deep(input::-webkit-outer-spin-button),
::v-deep(input::-webkit-inner-spin-button) {
  -webkit-appearance: none;
}
::v-deep(input[type='number']) {
  -moz-appearance: textfield;
}
::v-deep(inpit) {
  border: none;
}
::v-deep(.el-cascader) {
  width: 100%;
}

/* WebKit浏览器滚动条样式 */
.page::-webkit-scrollbar {
  width: 6px;
}

.page::-webkit-scrollbar-track {
  background: #f1f1f1;
  border-radius: 4px;
}

.page::-webkit-scrollbar-thumb {
  background: #c1c1c1;
  border-radius: 4px;
}

.page::-webkit-scrollbar-thumb:hover {
  background: #a8a8a8;
}
</style>
