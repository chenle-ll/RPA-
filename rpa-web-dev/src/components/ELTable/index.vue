<template>
  <div class="table-box">
    <!-- :header-cell-style="{
          'border-bottom': 'none',
        }" -->
    <el-table
      :data="tableData.list"
      :border="!hideBorder"
      :show-summary="showSummary"
      style="width: 100%"
      :height="
        tableData.total
          ? 'calc(100% - 62px)'
          : tableHeight
          ? tableHeight
          : '100%'
      "
      :row-style="{ height: '56px' }"
      :header-row-style="{ height: '56px' }"
      :tree-props="treeProps"
      :row-key="rowKey || 'id'"
      @selection-change="handleSelectionChange"
      :summary-method="getSummaries"
      @row-click="tableRowClick"
      :span-method="spanMethod"
      cell-class-name="cell-class-name"
      header-cell-class-name="header-cell-class-name"
      class="table"
      :class="hideBorder ? 'hide-border' : ''"
      ref="table"
      :show-header="!hideHeader"
      @sort-change="sortChange"
      :lazy="lazy"
      :load="load"
    >
      <!-- load,异步加载数据，lazy为true生效 -->
      <!-- row-key="personPkid" -->
      <el-table-column v-if="hasExpand" type="expand">
        <template #default="{ row }">
          <slot name="expand" v-bind:row="row"></slot>
        </template>
      </el-table-column>
      <el-table-column
        v-if="selection"
        type="selection"
        width="55"
        :reserve-selection="selection"
      />
      <el-table-column
        v-if="hasIndex"
        type="index"
        width="70"
        label="序号"
        align="center"
      />
      <el-table-column
        :label="item.label"
        :prop="item.prop"
        :width="item.width"
        v-for="(item, index) in tableData.headerList"
        :key="index"
        :align="item.align ? item.align : 'left'"
        :sortable="item.sortable"
      >
        <!-- 排序，在headerList中添加sortable -->
        <!-- 使header换行 -->
        <template #header v-if="item.slotHeader1">
          <span class="slot-header">{{ item.slotHeader1 }}</span>
          <span class="slot-header">{{ item.slotHeader2 }}</span>
        </template>

        <!-- 默认单行表头 -->
        <template #default="{ row }">
          <slot
            v-if="item.slotName"
            :name="item.slotName"
            v-bind:row="row"
            :slotName="item.slotName"
          ></slot>

          <!-- 多级表头 只要存在child就会显示多级表头 事例：统计分析-超期计划作业统计：StatisticsDelayWork-->
          <template v-else-if="item.child && item.child.length > 0">
            <el-table-column
              v-for="(i, childIndex) in item.child"
              :prop="i.prop"
              :key="childIndex + 100"
              :label="i.label"
              :align="item.align ? item.align : 'left'"
            >
              <template #default="{ row }">
                <slot
                  v-if="i.slotName"
                  :name="i.slotName"
                  v-bind:row="row"
                  :slotName="i.slotName"
                ></slot>
                <span v-else>
                  {{ row[i.prop] }}
                </span>
              </template>
            </el-table-column>
          </template>

          <span v-else> {{ row[item.prop] }} </span>
        </template>
      </el-table-column>

      <el-table-column
        :width="btnWidth"
        label="操作"
        class-name="operate"
        v-if="showButton"
      >
        <template #default="{ row, $index }">
          <slot name="btn" :row="row" :index="$index"> </slot>
        </template>
      </el-table-column>
      <template #empty>
        <slot name="tableempty" :hideEmptyIcon="hideEmptyIcon">
          <div class="table-empty">
            <p>暂无数据</p>
          </div>
        </slot>
      </template>
    </el-table>

    <div class="demo-pagination-block" v-if="tableData.total">
      <el-pagination
        v-model:current-page="currentPage4"
        v-model:page-size="pageSize4"
        :page-sizes="[10, 15, 20, 25, 30, 50, 75, 100]"
        :small="small"
        :disabled="disabled"
        :background="background"
        :pager-count="7"
        layout="total, prev, pager, next,sizes"
        :total="tableData.total"
        @size-change="handleSizeChange"
        @current-change="handleCurrentChange"
      />
    </div>
  </div>
</template>

<script setup lang="ts">
import type { TableColumnCtx } from 'element-plus'
import { ElMessage } from 'element-plus'

//  如需要树table，需要添加treeProps
const props = defineProps<{
  tableData: { list: []; headerList: []; total?: 0 }
  hasIndex?: false
  showButton?: false
  btnWidth?: '120px'
  hideBorder?: false
  treeProps?: { children: 'children'; hasChildren: 'hasChildren' }
  showSummary?: false
  selection?: false
  summaryData?: {}
  hideEmptyIcon?: false
  hasExpand?: false
  spanMethod?: any
  tableHeight?: any
  rowKey?: string
  hideHeader?: false
  maxSelectNumber?: number //多选最大选中个数
  lazy?: false
  loadFunc?: Function
}>()
const table = ref()
const currentPage4 = ref(1)
const pageSize4 = ref(25)
const small = ref(false)
const disabled = ref(false)
const background = ref(false)
const selectedRow = ref([])
const handleSizeChange = (val: number) => {
  // currentPage4.value = 1;
  emits('getList', { size: val, page: currentPage4.value })
}
const handleCurrentChange = (val: number) => {
  emits('getList', { page: val, size: pageSize4.value })
  // scrollToTop();
}
// console.log(props.tableData);
const emits = defineEmits([
  'getList',
  'update:selectTable',
  'rowClick',
  'sortChange'
])

const handleSelectionChange = (rows: any) => {
  if (props.maxSelectNumber) {
    // 限制选中，设置为1则只能选中一个
    if (props.maxSelectNumber == 1 && rows.length > props.maxSelectNumber) {
      table.value!.toggleRowSelection(rows[0], false)
      table.value!.toggleRowSelection(rows[1], true)
      selectedRow.value = rows[1]
      // if (rows.length > props.maxSelectNumber) {
      // 如果选择了多个项，则只保留最后一个选择的项
      // const lastSelected = rows[rows.length - 1]
      // table.value.clearSelection() // 清空所有选择
      // table.value.toggleRowSelection(lastSelected, true) // 仅选择最后点击的行
      // selectedRow.value = lastSelected // 更新选中项
      // selectedRow.value = rows // 更新选中项
    } else {
      selectedRow.value = rows || [] // 仅保留单选项
    }
  }
  if (props.maxSelectNumber) {
    emits('update:selectTable', [...selectedRow.value])
  } else {
    emits('update:selectTable', rows)
  }
}
interface SummaryMethodProps<T = any> {
  columns: TableColumnCtx<T>[]
  data: T[]
}
const getSummaries = (param: SummaryMethodProps) => {
  const { columns, data } = param

  const sums: string[] = []
  sums[0] = '合计'
  props.tableData.headerList.map((item, index) => {
    sums[index + 1] = props.summaryData[item.prop]
      ? props.summaryData[item.prop]
      : '/'
  })

  // columns.forEach((column, index) => {
  //   if (index === 0) {
  //     sums[index] = "合计";
  //     return;
  //   }
  //   const values = data.map((item) => Number(item[column.property]));
  //   if (!values.every((value) => Number.isNaN(value))) {
  //     sums[index] = `$ ${values.reduce((prev, curr) => {
  //       console.log(curr);
  //       const value = Number(curr);
  //       if (!Number.isNaN(value)) {
  //         return prev + curr;
  //       } else {
  //         return prev;
  //       }
  //     }, 0)}`;
  //   } else {
  //     sums[index] = "/";
  //   }
  // });

  return sums
}
const tableRowClick = (row: any, column: any, event: Event) => {
  emits('rowClick', row)
  // 当启用选择功能时，点击行自动切换选择状态
  if (props.selection) {
    table.value.toggleRowSelection(row)
  }
}
const toggleSelection = (rows?: any, ignoreSelectable?: boolean) => {
  if (rows) {
    rows.forEach((row) => {
      table.value!.toggleRowSelection(row, undefined, ignoreSelectable)
    })
  } else {
    table.value!.clearSelection()
  }
}
// const tableContainer = ref();
// // 滚动到顶部
// const scrollToTop = () => {
//   console.log(1);
//   // window.scrollTo({
//   //   top: -100,
//   //   behavior: "smooth", // 平滑滚动
//   // });
//   if (tableContainer.value) {
//     tableContainer.value.scrollTop = 10;
//   }
// };
const doLayoutTable = () => {
  nextTick(() => {
    table.value.doLayout()
  })
}

interface User {
  id: number
  date: string
  name: string
  address: string
  hasChildren?: boolean
  children?: User[]
}

const load = (
  row: User,
  treeNode: unknown,
  resolve: (data: User[]) => void
) => {
  console.log()
  if (props.loadFunc) {
    props.loadFunc(row, treeNode, resolve)
  }
}

const sortChange = (data: { column: any; prop: string; order: any }) => {
  emits('sortChange', data)
}

defineExpose({ currentPage4, pageSize4, toggleSelection, doLayoutTable, load })
</script>
,

<style lang="scss" scoped>
.operate .cell {
  display: flex;
}
.demo-pagination-block {
  display: flex;
  justify-content: right;
  margin-top: 15px;
  // margin-bottom: 50px;
}
::v-deep(.el-table__inner-wrapper::before) {
  display: none;
}
.hide-border {
  ::deep(.el-table__border-left-patch, .el-table__border-left-patch::after) {
    display: none;
  }
  .el-table__border-left-patch,
  .el-table__border-left-patch::after {
    display: none;
  }
}
.table-box {
  width: 100%;
  ::v-deep(.el-table__inner-wrapper) {
    height: 100% !important;
    &::before {
      display: none;
    }
  }
  ::v-deep(.el-table__expanded-cell) {
    padding: 0;
  }
  :deep {
    .number {
      margin-right: 6px;
      color: #69748a;
      border: 1px solid #d5d7e1;
      border-radius: 4px;
    }
    .el-pager li.is-active {
      color: #3d80fc;
      border: 1px solid #3d80fc;
    }
    .el-pager li:last-child {
      margin-right: unset;
    }
    .el-pagination__total {
      color: #69748a;
    }
    .el-input__inner {
      color: #69748a;
      font-size: 14px;
    }
  }
}
::v-deep(.el-table__footer-wrapper) {
  tr {
    height: 50px;
  }
}
.table-empty {
  width: 100%;
  height: 100%;
  font-size: 14px;
  & > img {
    width: 50%;
    max-width: 200px;
  }
}

.table {
  :deep {
    .cell-class-name {
      span {
        color: #69748a;
        font-weight: 400;
        font-size: 14px;
        // font-family: PingFangSC-Regular;
        letter-spacing: 0.26px;
      }
    }

    .header-cell-class-name {
      background: #f0f2f7 !important;
      opacity: 0.8;
      .cell {
        color: #31415f;
        font-weight: 400;
        font-size: 14px;
        // font-family: PingFangSC-Regular;
        line-height: 22px;
        letter-spacing: 0;
      }
    }
    td.el-table__cell {
      border-bottom: 0.5px solid #f3f3f5;
    }
  }
}
//   display: flex;
//   flex-direction: column;
//   width: 100%;
// }
.slot-header {
  display: block;
}
</style>
<style lang="scss">
.el-table--border::after {
  display: none;
}
.el-table--border::before {
  display: none;
}
.el-table--border .el-table__cell {
  border-right: unset;
}
.el-table__border-left-patch {
  display: none;
}
</style>
