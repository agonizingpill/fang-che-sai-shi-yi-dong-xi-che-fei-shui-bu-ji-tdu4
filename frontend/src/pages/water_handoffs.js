        import {workspace} from '../workspace.js';
        import {el} from '../dom.js';

        const page = {
  "title": "签回满桶和对侧空桶",
  "module": "废液桶移交回执",
  "caption": "废液桶移交回执",
  "detail": "满桶确认后，还须核对接班空桶才能核销工位异常。",
  "path": "/water_handoffs",
  "columns": [
    {
      "name": "code",
      "label": "编号"
    },
    {
      "name": "ticket",
      "label": "处置单"
    },
    {
      "name": "full_bucket",
      "label": "满桶编号"
    },
    {
      "name": "empty_code",
      "label": "对侧空桶确认码"
    },
    {
      "name": "receiver",
      "label": "转运核对员"
    }
  ],
  "layout": "flip",
  "view": "stack",
  "actions": [
    {
      "name": "handoff_water",
      "label": "核销废液桶移交",
      "path": "/water_handoffs/handoff-water",
      "fields": [
        {
          "name": "code",
          "label": "核销号",
          "kind": "text",
          "initial": "HW-24"
        },
        {
          "name": "ticket",
          "label": "异常卡",
          "kind": "text",
          "initial": "LEAK-24"
        },
        {
          "name": "full_bucket",
          "label": "满桶号",
          "kind": "text",
          "initial": "DR-17"
        },
        {
          "name": "empty_code",
          "label": "对侧空桶码",
          "kind": "text",
          "initial": "EMP-21"
        },
        {
          "name": "receiver",
          "label": "签收队",
          "kind": "text",
          "initial": "岚沟后勤转运组"
        }
      ],
      "help": "在值勤交接时录入两侧桶号。",
      "roles": [
        "reviewer"
      ],
      "success": "已写入"
    }
  ]
};

        export const {title} = page;
        export const key = "water_handoffs";
        export async function render(root, role) {
          await workspace(root, role, page);

        }
