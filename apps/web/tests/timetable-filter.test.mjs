import assert from "node:assert/strict";
import test from "node:test";
import { filterTimetableEntries } from "../lib/timetable.ts";

const entries = [
  { id: "1", title: "软件工程", teacher: "张老师", room: "A101", weekday: 1 },
  { id: "2", title: "数据库", teacher: "李老师", room: "B202", weekday: 7, is_all_day: true },
  { id: "3", title: "软件实践", teacher: "", room: "", weekday: 2 },
];

test("空搜索保留全部条目和原有顺序，不修改输入", () => {
  const before = structuredClone(entries);
  assert.deepEqual(filterTimetableEntries(entries, "  ", null), entries);
  assert.deepEqual(entries, before);
  assert.deepEqual(filterTimetableEntries([], "软件", null), []);
});

test("支持课名、教师、教室及大小写不敏感搜索", () => {
  assert.deepEqual(filterTimetableEntries(entries, "软件", null).map((e) => e.id), ["1", "3"]);
  assert.deepEqual(filterTimetableEntries(entries, "李老师", null).map((e) => e.id), ["2"]);
  assert.deepEqual(filterTimetableEntries(entries, "a101", null).map((e) => e.id), ["1"]);
});

test("多个关键词可跨字段匹配，且必须全部命中", () => {
  assert.deepEqual(filterTimetableEntries(entries, "  软件\t张老师 a101  ", null).map((e) => e.id), ["1"]);
  assert.deepEqual(filterTimetableEntries(entries, "软件 B202", null), []);
  assert.deepEqual(filterTimetableEntries(entries, "不存在", null), []);
});

test("星期可独立筛选或叠加搜索，包含周日和全天实践", () => {
  assert.deepEqual(filterTimetableEntries(entries, "", 7).map((e) => e.id), ["2"]);
  assert.deepEqual(filterTimetableEntries(entries, "软件", 2).map((e) => e.id), ["3"]);
  assert.deepEqual(filterTimetableEntries(entries, "软件", 7), []);
});
