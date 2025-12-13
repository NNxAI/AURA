import React from "react";

interface CellProps extends React.TdHTMLAttributes<HTMLTableDataCellElement> {
  children?: React.ReactNode;
  className?: string;
}

const Cell = React.forwardRef<HTMLDivElement, CellProps>(function Cell(
  { children, className, ...otherProps }: CellProps,
  ref
) {
  return (
    <td {...otherProps}>
      <div
        className={`flex h-12 w-full items-center gap-2 px-6 ${className || ''}`}
        ref={ref}
      >
        {children}
      </div>
    </td>
  );
});

interface HeaderCellProps
  extends React.ThHTMLAttributes<HTMLTableHeaderCellElement> {
  children?: React.ReactNode;
  icon?: React.ReactNode;
  className?: string;
}

const HeaderCell = React.forwardRef<HTMLDivElement, HeaderCellProps>(
  function HeaderCell(
    { children, icon = null, className, ...otherProps }: HeaderCellProps,
    ref
  ) {
    return (
      <th {...otherProps}>
        <div
          className={`flex h-10 w-full items-center gap-2 px-6 text-left ${className || ''}`}
          ref={ref}
        >
          {children ? (
            <span className="text-xs font-medium text-slate-500 dark:text-slate-400 uppercase tracking-wider whitespace-nowrap">
              {children}
            </span>
          ) : null}
          {icon ? (
            <span className="text-slate-500 dark:text-slate-400">
              {icon}
            </span>
          ) : null}
        </div>
      </th>
    );
  }
);

interface HeaderRowProps extends React.HTMLAttributes<HTMLTableRowElement> {
  children?: React.ReactNode;
  className?: string;
}

const HeaderRow = React.forwardRef<HTMLTableRowElement, HeaderRowProps>(
  function HeaderRow(
    { children, className, ...otherProps }: HeaderRowProps,
    ref
  ) {
    return (
      <tr 
        className={`border-b border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-900/50 ${className || ''}`} 
        ref={ref} 
        {...otherProps}
      >
        {children}
      </tr>
    );
  }
);

interface RowProps extends React.HTMLAttributes<HTMLTableRowElement> {
  children?: React.ReactNode;
  clickable?: boolean;
  className?: string;
}

const Row = React.forwardRef<HTMLTableRowElement, RowProps>(function Row(
  { children, clickable = false, className, ...otherProps }: RowProps,
  ref
) {
  return (
    <tr
      className={`group border-t border-slate-100 dark:border-slate-700/50 ${
        clickable ? "hover:bg-slate-50/50 dark:hover:bg-slate-700/30 cursor-pointer" : "hover:bg-slate-50/50 dark:hover:bg-slate-700/30"
      } transition-colors ${className || ''}`}
      ref={ref}
      {...otherProps}
    >
      {children}
    </tr>
  );
});

interface TableRootProps extends React.TableHTMLAttributes<HTMLTableElement> {
  header?: React.ReactNode;
  children?: React.ReactNode;
  className?: string;
}

const TableRoot = React.forwardRef<HTMLTableElement, TableRootProps>(
  function TableRoot(
    { header, children, className, ...otherProps }: TableRootProps,
    ref
  ) {
    return (
      <table
        className={`w-full ${className || ''}`}
        ref={ref}
        {...otherProps}
      >
        <thead>{header}</thead>
        <tbody className="divide-y divide-slate-200 dark:divide-slate-700">
          {children}
        </tbody>
      </table>
    );
  }
);

export const Table = Object.assign(TableRoot, {
  Cell,
  HeaderCell,
  HeaderRow,
  Row,
});
