<template>
  <div class="shudu">
    <h1>数独生成器</h1>
    <div class="sudoku-grid">
      <div
        v-for="(row, rowIndex) in sudokuBoard"
        :key="rowIndex"
        class="sudoku-row"
      >
        <input
          v-for="(num, colIndex) in row"
          :key="colIndex"
          type="number"
          min="1"
          max="9"
          v-model="sudokuBoard[rowIndex][colIndex]"
          class="sudoku-cell"
        />
      </div>
    </div>
    <button @click="generateSudoku">生成数独</button>
    <div v-if="solved" class="solution">
      <h2>生成的数独解:</h2>
      <div class="sudoku-grid">
        <div
          v-for="(row, rowIndex) in sudokuBoard"
          :key="'solved-' + rowIndex"
          class="sudoku-row"
        >
          <span
            v-for="(num, colIndex) in row"
            :key="'solved-cell-' + colIndex"
            class="sudoku-cell"
          >
            {{ num }}
          </span>
        </div>
      </div>
    </div>
  </div>
</template>

<script lang="ts">
import { defineComponent } from "vue";

export default defineComponent({
  data() {
    return {
      sudokuBoard: Array.from({ length: 9 }, () => Array<number>(9).fill(0)), // 使用类型注释
      solved: false,
    };
  },
  methods: {
    generateSudoku(): void {
      const board: number[][] = this.sudokuBoard.map((row) =>
        row.map((num) => num || 0)
      ); // 确保是数字二维数组

      if (this.solveSudoku(board)) {
        this.sudokuBoard = board;
        this.solved = true;
      } else {
        alert("数独无解！");
        this.solved = false;
      }
    },
    solveSudoku(board: number[][]): boolean {
      // 添加参数类型
      for (let row = 0; row < 9; row++) {
        for (let col = 0; col < 9; col++) {
          if (board[row][col] === 0) {
            for (let num = 1; num <= 9; num++) {
              if (this.isValid(board, row, col, num)) {
                board[row][col] = num; // 填入数
                if (this.solveSudoku(board)) {
                  return true;
                }
                board[row][col] = 0; // 回溯
              }
            }
            return false; // 没有可填的数字
          }
        }
      }
      return true; // 完成
    },
    isValid(board: number[][], row: number, col: number, num: number): boolean {
      // 添加参数类型
      for (let i = 0; i < 9; i++) {
        if (
          board[row][i] === num ||
          board[i][col] === num ||
          board[3 * Math.floor(row / 3) + Math.floor(i / 3)][
            3 * Math.floor(col / 3) + (i % 3)
          ] === num
        ) {
          return false;
        }
      }
      return true;
    },
  },
});
</script>

<style>
.sudoku-grid {
  display: grid;
  grid-template-columns: repeat(9, 40px);
  grid-gap: 2px;
  margin-bottom: 20px;
  justify-content: center;
}

.sudoku-row {
  display: contents;
}

.sudoku-cell {
  width: 40px;
  height: 40px;
  text-align: center;
  font-size: 20px;
  border: 1px solid black;
}

button {
  margin-top: 20px;
}

.solution {
  margin-top: 20px;
}

.solution .sudoku-cell {
  font-weight: bold;
}
.shudu {
  text-align: center;
}
</style>
