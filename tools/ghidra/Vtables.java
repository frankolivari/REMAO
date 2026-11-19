import ghidra.app.script.GhidraScript;
import ghidra.program.model.symbol.*;
import ghidra.program.model.address.*;
import java.io.*;
public class Vtables extends GhidraScript {
  public void run() throws Exception {
    PrintWriter w = new PrintWriter(new FileWriter("/home/claude/re/vtables.txt"));
    SymbolIterator it = currentProgram.getSymbolTable().getAllSymbols(true);
    while (it.hasNext()) {
      Symbol s = it.next();
      if (!s.getName().contains("vftable")) continue;
      Address a = s.getAddress();
      StringBuilder sb = new StringBuilder();
      sb.append(s.getName(true)).append(" @ ").append(a);
      for (int i = 0; i < 40; i++) {
        int v = getInt(a.add(i * 4));
        Address t = toAddr(v & 0xffffffffL);
        if (getFunctionAt(t) == null && i > 0) break;
        sb.append(" | ").append(i).append(":").append(Integer.toHexString(v));
      }
      w.println(sb);
    }
    w.close();
  }
}
